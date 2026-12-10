"""Shared supervised training loop: per-packet CE + halting BCE for any registered StreamingModel.

    python -m spiky.train.train_teacher configs/train/teacher_synthetic.yaml [key=value ...]
    python -m spiky.train.train_teacher configs/train/baseline_synthetic.yaml model.name=cnn_lstm

`model.name` selects the model from spiky/baselines/registry.py; the rest of the `model` block is
its config. Writes runs/<name>/{config.json, metrics.jsonl, metrics.csv, best.pt, last.pt}.
Stage 1 of the spiking student uses this loop unchanged; Stage 2 adds distillation terms.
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
from spiky.metrics.classification import prefix_metrics
from spiky.models.base import StreamingModel
from spiky.train.losses import halting_bce, inverse_frequency_weights, per_packet_ce
from spiky.train.targets import halting_targets
from spiky.utils.config import load_config
from spiky.utils.logging import RunLogger
from spiky.utils.seed import seed_everything, worker_init_fn


def build_model(cfg, num_classes: int) -> StreamingModel:
    """Any registered model: `model.name` picks it, the rest of `model` is its config."""
    mcfg = dict(OmegaConf.to_container(cfg.model, resolve=True))
    name = mcfg.pop("name", "mamba_teacher")
    return registry_build(name, num_classes, **mcfg)


@torch.no_grad()
def evaluate(model, loader, device, num_classes: int) -> dict[str, float]:
    model.eval()
    logits, lengths, labels = [], [], []
    for batch in loader:
        batch = batch.to(device)
        out = model(batch)
        # pad every batch's time axis to L_MAX so they can be concatenated
        L = out.logits.shape[1]
        pad = torch.zeros(out.logits.shape[0], 64 - L, num_classes, device=device)
        logits.append(torch.cat([out.logits, pad], 1))
        lengths.append(batch.length)
        labels.append(batch.label)
    return prefix_metrics(torch.cat(logits), torch.cat(lengths), torch.cat(labels), num_classes)


def main(argv: list[str]) -> dict[str, float]:
    cfg = load_config(argv[0], argv[1:])
    seed_everything(cfg.seed)
    device = torch.device(cfg.device if torch.cuda.is_available() or cfg.device == "cpu" else "cpu")
    data_dir = Path(cfg.data.dir)
    train_ds = NPZFlowDataset(data_dir / "train.npz", cfg.data.label_key)
    val_ds = NPZFlowDataset(data_dir / "val.npz", cfg.data.label_key)
    test_ds = NPZFlowDataset(data_dir / "test.npz", cfg.data.label_key)
    num_classes = max(train_ds.num_classes, val_ds.num_classes, test_ds.num_classes)
    g = torch.Generator().manual_seed(cfg.seed)
    mk = lambda ds, shuffle: DataLoader(ds, batch_size=cfg.train.batch_size, shuffle=shuffle,  # noqa: E731
                                        collate_fn=collate_flows, num_workers=cfg.train.num_workers,
                                        worker_init_fn=worker_init_fn, generator=g)
    train_dl, val_dl, test_dl = mk(train_ds, True), mk(val_ds, False), mk(test_ds, False)

    model = build_model(cfg, num_classes).to(device)
    n_params = model.count_parameters()
    class_w = inverse_frequency_weights(train_ds.class_counts(), cfg.train.class_weight_power).to(device) \
        if cfg.train.class_weight_power > 0 else None
    opt = torch.optim.AdamW(model.parameters(), lr=cfg.train.lr, weight_decay=cfg.train.weight_decay)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=cfg.train.lr, total_steps=cfg.train.epochs * len(train_dl),
                                                pct_start=0.1) if cfg.train.one_cycle else None
    run_dir = Path(cfg.run_dir) / cfg.name
    logger = RunLogger(run_dir, OmegaConf.to_container(cfg, resolve=True), cfg.track.wandb, run_name=cfg.name)
    print(f"[train] {cfg.name}: {n_params:,} params, {len(train_ds)} train flows, "
          f"{num_classes} classes, device {device}")

    best, best_state, step = -1.0, None, 0
    for epoch in range(cfg.train.epochs):
        model.train()
        t0, tot, n = time.time(), 0.0, 0
        for batch in train_dl:
            batch = batch.to(device)
            mask = batch.mask()
            out = model(batch)
            loss_ce = per_packet_ce(out.logits, batch.label, mask, class_w, cfg.train.time_weight_growth)
            tgt = halting_targets(out.logits, batch.label, mask)
            loss_halt = halting_bce(out.p_halt, tgt, mask)
            loss = loss_ce + cfg.train.lambda_halt * loss_halt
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
        row = {"epoch": epoch, "train_loss": tot / n, "epoch_s": time.time() - t0,
               **{f"val/{k}": v for k, v in val.items()}}
        logger.log(row, step=step)
        print(f"  epoch {epoch:3d} loss {tot / n:.4f} val acc {val['acc']:.3f} f1 {val['macro_f1']:.3f} "
              f"f1@1 {val['macro_f1@1']:.3f} f1@8 {val['macro_f1@8']:.3f} ({row['epoch_s']:.1f}s)")
        if val["macro_f1"] > best:
            best = val["macro_f1"]
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
            torch.save({"model": best_state, "config": OmegaConf.to_container(cfg, resolve=True),
                        "num_classes": num_classes, "epoch": epoch, "val": val}, run_dir / "best.pt")
    torch.save({"model": model.state_dict(), "config": OmegaConf.to_container(cfg, resolve=True),
                "num_classes": num_classes}, run_dir / "last.pt")
    model.load_state_dict(best_state)
    test = evaluate(model, test_dl, device, num_classes)
    logger.log({f"test/{k}": v for k, v in test.items()}, step=step)
    print("[test] " + " ".join(f"{k}={v:.3f}" for k, v in test.items()))
    logger.close()
    return test


if __name__ == "__main__":
    main(sys.argv[1:])
