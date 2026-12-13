"""Shared supervised training loop: per-packet CE + halting BCE for any registered StreamingModel.

    python -m spiky.train.train_teacher configs/train/teacher_synthetic.yaml [key=value ...]
    python -m spiky.train.train_teacher configs/train/baseline_synthetic.yaml model.name=cnn_lstm

`model.name` selects the model from spiky/baselines/registry.py; the rest of the `model` block is
its config. Writes runs/<name>/{config.json, metrics.jsonl, metrics.csv, best.pt, last.pt}.
Stage 1 of the spiking student uses this loop unchanged; with `train.distill` set it runs Stage 2
(teacher online, `spiky.train.distill`).
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import torch
from omegaconf import OmegaConf
from torch.utils.data import DataLoader

from spiky.baselines.registry import build_model as registry_build
from spiky.data import NPZFlowDataset, collate_flows
from spiky.data.dataset import load_meta
from spiky.metrics.classification import prefix_metrics
from spiky.metrics.spikes import SpikeRecorder
from spiky.models.base import StreamingModel
from spiky.train.losses import halting_bce, inverse_frequency_weights, per_packet_ce
from spiky.train.targets import halting_targets
from spiky.utils.config import load_config
from spiky.utils.logging import RunLogger
from spiky.utils.seed import seed_everything, worker_init_fn


def data_view(cfg) -> str:
    """The shortcut-feature view every model of a run sees (configs/default.yaml `data.shortcut_features`;
    "keep" for configs and checkpoints from before it existed)."""
    return str(cfg.get("data", {}).get("shortcut_features", "keep") or "keep")


def num_classes_of(data_dir: Path, label_key: str, seen: int) -> int:
    """Class count from the dataset's meta.json (fine or shared list), so the head does not depend on which
    classes a split happens to contain; `seen` (max label + 1) when there is no meta."""
    meta_path = Path(data_dir) / "meta.json"
    if not meta_path.exists():
        return seen
    meta = load_meta(meta_path)
    names = meta.get("shared_classes" if label_key == "shared_label" else "fine_classes")
    return max(len(names), seen) if names else seen


def build_model(cfg, num_classes: int) -> StreamingModel:
    """Any registered model: `model.name` picks it, the rest of `model` is its config."""
    mcfg = dict(OmegaConf.to_container(cfg.model, resolve=True))
    name = mcfg.pop("name", "mamba_teacher")
    return registry_build(name, num_classes, **mcfg)


def compile_steps(model: torch.nn.Module, backend: str | bool | None) -> int:
    """torch.compile the per-packet core of every spiking block (`train.compile_step`), so the ~50 small
    kernels of one packet step run as a few fused ones; the maths is unchanged. Off (false/None) by
    default; true means the inductor backend (needs Triton, so CUDA on Linux, e.g. Kaggle), a string
    names another backend ("aot_eager" in the tests). Returns the number of blocks compiled."""
    if not backend:
        return 0
    backend = "inductor" if backend is True else str(backend)
    import torch._dynamo as dynamo
    # one code object, several blocks x train/eval x the last short batch: keep them all compiled
    for knob in ("recompile_limit", "cache_size_limit"):
        if hasattr(dynamo.config, knob):
            setattr(dynamo.config, knob, max(64, getattr(dynamo.config, knob)))
    n = 0
    for m in model.modules():
        core = getattr(type(m), "_core_step", None)
        if core is not None and "_core_step" not in m.__dict__:
            m._core_step = torch.compile(core.__get__(m), backend=backend)
            n += 1
    return n


@torch.no_grad()
def evaluate(model, loader, device, num_classes: int) -> dict[str, float]:
    """Prefix metrics on a split; for a spiking model also the spike rate per spiking module
    (`spike_rate/<module>`) and the mean (`spike_rate`), which the Stage 1 gate reads."""
    model.eval()
    logits, lengths, labels = [], [], []
    spiking = bool(model.spiking_modules())
    spikes, numel = {}, {}                      # per module, summed over batches (batch sizes differ)
    with SpikeRecorder(model) as rec:
        for batch in loader:
            batch = batch.to(device, non_blocking=True)
            rec.reset()
            out = model(batch)
            for name, r in rec.summary().items():
                spikes[name] = spikes.get(name, 0.0) + r["spikes"]
                numel[name] = numel.get(name, 0) + r["numel"]
            # pad every batch's time axis to L_MAX so they can be concatenated
            L = out.logits.shape[1]
            pad = torch.zeros(out.logits.shape[0], 64 - L, num_classes, device=device)
            logits.append(torch.cat([out.logits, pad], 1))
            lengths.append(batch.length)
            labels.append(batch.label)
    metrics = prefix_metrics(torch.cat(logits), torch.cat(lengths), torch.cat(labels), num_classes)
    if spiking and numel:
        metrics["spike_rate"] = sum(spikes.values()) / max(1, sum(numel.values()))
        for name in spikes:
            metrics[f"spike_rate/{name}"] = spikes[name] / max(1, numel[name])
    return metrics


def spike_rate_gate(metrics: dict[str, float], bounds) -> list[str]:
    """Names of spiking modules (encoder excluded) whose rate is outside [lo, hi]; empty = gate passes."""
    if not bounds:
        return []
    lo, hi = float(bounds[0]), float(bounds[1])
    return [k.split("/", 1)[1] for k, v in metrics.items()
            if k.startswith("spike_rate/") and not k.endswith("encoder") and not (lo <= v <= hi)]


def main(argv: list[str]) -> dict[str, float]:
    cfg = load_config(argv[0], argv[1:])
    seed_everything(cfg.seed)
    device = torch.device(cfg.device if torch.cuda.is_available() or cfg.device == "cpu" else "cpu")
    if cfg.device != "cpu" and device.type == "cpu":
        print(f"[train] WARNING: device {cfg.device!r} requested but CUDA is not available; running on CPU")
    data_dir = Path(cfg.data.dir)
    view = data_view(cfg)
    train_ds = NPZFlowDataset(data_dir / "train.npz", cfg.data.label_key, view)
    val_ds = NPZFlowDataset(data_dir / "val.npz", cfg.data.label_key, view)
    test_ds = NPZFlowDataset(data_dir / "test.npz", cfg.data.label_key, view)
    num_classes = num_classes_of(data_dir, cfg.data.label_key,
                                 max(train_ds.num_classes, val_ds.num_classes, test_ds.num_classes))
    g = torch.Generator().manual_seed(cfg.seed)
    mk = lambda ds, shuffle: DataLoader(ds, batch_size=cfg.train.batch_size, shuffle=shuffle,  # noqa: E731
                                        collate_fn=collate_flows, num_workers=cfg.train.num_workers,
                                        worker_init_fn=worker_init_fn, generator=g,
                                        pin_memory=device.type == "cuda")
    train_dl, val_dl, test_dl = mk(train_ds, True), mk(val_ds, False), mk(test_ds, False)

    model = build_model(cfg, num_classes).to(device)
    n_params = model.count_parameters()
    class_w = inverse_frequency_weights(train_ds.class_counts(), cfg.train.class_weight_power).to(device) \
        if cfg.train.class_weight_power > 0 else None
    opt = torch.optim.AdamW(model.parameters(), lr=cfg.train.lr, weight_decay=cfg.train.weight_decay)
    total_steps = cfg.train.epochs * len(train_dl)
    # warm-up 10 % of the steps; at least 1.5 steps, else OneCycleLR divides by zero on a 10-step run
    pct = min(0.5, max(0.1, 1.5 / max(1, total_steps)))
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=cfg.train.lr, total_steps=total_steps,
                                                pct_start=pct) if cfg.train.one_cycle and total_steps >= 3 else None
    run_dir = Path(cfg.run_dir) / cfg.name
    logger = RunLogger(run_dir, OmegaConf.to_container(cfg, resolve=True), cfg.track.wandb, run_name=cfg.name)
    n_compiled = compile_steps(model, cfg.train.get("compile_step", None))
    if n_compiled:
        print(f"[train] compiled the per-packet step of {n_compiled} block(s) ({cfg.train.compile_step})")
    dev_name = torch.cuda.get_device_name(device) if device.type == "cuda" else "cpu"
    print(f"[train] {cfg.name}: {n_params:,} params, {len(train_ds)} train flows, "
          f"{num_classes} classes ({cfg.data.label_key}), TTL/window {view}, device {device} ({dev_name})")
    rate_bounds = cfg.train.get("spike_rate_bounds", None)
    distiller = None
    if cfg.train.get("distill", None):                       # Stage 2 of the spiking student
        from spiky.train.distill import Distiller
        distiller = Distiller(cfg, model, device, view, num_classes, cfg.train.epochs, len(train_dl))

    best, best_state, step = -1.0, None, 0
    for epoch in range(cfg.train.epochs):
        model.train()
        t0, tot, n, tot_ce, parts_sum = time.time(), 0.0, 0, 0.0, {}
        for batch in train_dl:
            batch = batch.to(device, non_blocking=True)
            mask = batch.mask()
            out = model(batch, return_states=True) if distiller and distiller.needs_states else model(batch)
            loss_ce = per_packet_ce(out.logits, batch.label, mask, class_w, cfg.train.time_weight_growth)
            tgt = halting_targets(out.logits, batch.label, mask)
            loss_halt = halting_bce(out.p_halt, tgt, mask)
            loss = loss_ce + cfg.train.lambda_halt * loss_halt
            if distiller is not None:
                extra, parts = distiller.loss(batch, out, mask, cfg.train.time_weight_growth)
                loss = loss + extra
                for k, v in parts.items():
                    parts_sum[k] = parts_sum.get(k, 0.0) + v * batch.batch_size
            tot_ce += loss_ce.detach().item() * batch.batch_size
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), cfg.train.grad_clip)
            opt.step()
            if sched is not None:
                sched.step()
            tot += loss.detach().item() * batch.batch_size
            n += batch.batch_size
            step += 1
        val = evaluate(model, val_dl, device, num_classes)
        row = {"epoch": epoch, "train_loss": tot / n, "train_ce": tot_ce / n, "epoch_s": time.time() - t0,
               **{f"train_{k}": v / n for k, v in parts_sum.items()}, **{f"val/{k}": v for k, v in val.items()}}
        if distiller is not None:
            distiller.end_epoch(tot_ce / n)
        logger.log(row, step=step)
        extra = f" spikes {val['spike_rate']:.3f}" if "spike_rate" in val else ""
        outside = spike_rate_gate(val, rate_bounds)
        if outside:
            extra += f" GATE: {len(outside)} module(s) outside {list(rate_bounds)}: {outside[:3]}"
        print(f"  epoch {epoch:3d} loss {tot / n:.4f} val acc {val['acc']:.3f} f1 {val['macro_f1']:.3f} "
              f"f1@1 {val['macro_f1@1']:.3f} f1@8 {val['macro_f1@8']:.3f} ({row['epoch_s']:.1f}s){extra}")
        if val["macro_f1"] > best:
            best = val["macro_f1"]
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
            torch.save({"model": best_state, "config": OmegaConf.to_container(cfg, resolve=True),
                        "num_classes": num_classes, "epoch": epoch, "val": val}, run_dir / "best.pt")
    torch.save({"model": model.state_dict(), "config": OmegaConf.to_container(cfg, resolve=True),
                "num_classes": num_classes}, run_dir / "last.pt")
    model.load_state_dict(best_state)
    if not cfg.train.get("eval_test", True):        # tuning runs: choices are made on validation only, and
        print("[test] not evaluated (train.eval_test=false: a tuning run)")   # test is never even computed
        logger.close()
        return {}
    test = evaluate(model, test_dl, device, num_classes)
    logger.log({f"test/{k}": v for k, v in test.items()}, step=step)
    print("[test] " + " ".join(f"{k}={v:.3f}" for k, v in test.items() if "/" not in k))
    outside = spike_rate_gate(test, rate_bounds)
    if rate_bounds:
        print(f"[gate] spike rates in {list(rate_bounds)}: " + ("PASS" if not outside else f"FAIL {outside}"))
    logger.close()
    return test


if __name__ == "__main__":
    main(sys.argv[1:])
