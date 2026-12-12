"""Package the processed shards as one Kaggle dataset folder (training runs on Kaggle GPUs).

    python scripts/data/package_kaggle.py                          # both datasets -> dist/kaggle/spiky-nids-shards
    python scripts/data/package_kaggle.py --kaggle-id <user>/spiky-nids-shards
    kaggle datasets create -p dist/kaggle/spiky-nids-shards        # upload (private by default); needs approval
    kaggle datasets version -p dist/kaggle/spiky-nids-shards -m "rebuild"   # later updates

Refuses to package a dataset that fails contract validation or carries another schema version, so a
broken or stale build never reaches a training run. The folder holds, per dataset, the three split
shards, meta.json and the label audit, plus SHA256SUMS, a README and dataset-metadata.json. Raw captures
and the interim cache never leave this machine (they are also git-ignored).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spiky.data.contract import SCHEMA_VERSION  # noqa: E402
from spiky.data.shards import SPLITS, validate_dataset  # noqa: E402

CITATIONS = {
    "edge_iiotset": "Ferrag, Friha, Hamouda, Maglaras, Janicke. Edge-IIoTset: A New Comprehensive Realistic Cyber "
                    "Security Dataset of IoT and IIoT Applications for Centralized and Federated Learning. IEEE "
                    "Access 10 (2022). DOI 10.1109/ACCESS.2022.3165809.",
    "ton_iot": "Moustafa. A new distributed architecture for evaluating AI-based security systems at the edge: "
               "Network TON_IoT datasets. Sustainable Cities and Society 72 (2021). DOI 10.1016/j.scs.2021.102994. "
               "(TON_IoT is free for academic research; cite the dataset papers listed on its UNSW page.)",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def readme(datasets: list[str], metas: dict[str, dict], commit: str, dirty: bool) -> str:
    lines = ["# Spiky NIDS shards", "",
             "Packet-sequence shards for *Spiking Mamba for Streaming Network Intrusion Detection*, built from the "
             "raw PCAPs by `scripts/data/build_dataset.py` (contract schema v" f"{SCHEMA_VERSION}).", "",
             f"Code: https://github.com/ahmadali507/Spiky at commit `{commit or 'unknown'}`"
             + (" (working tree had uncommitted changes when packaged)" if dirty else "") + ".", "",
             "## Layout", ""]
    for d in datasets:
        lines.append(f"- `{d}/` train.npz, val.npz, test.npz, meta.json, {d}_label_audit.md")
    lines += ["", "## Arrays per split (`np.load`)", "",
              "| key | shape | dtype | meaning |", "|---|---|---|---|",
              "| header | (N, 64, 19) | float16 | per-packet header features, z-scored with this dataset's train "
              "statistics (meta.json `normalization`) |",
              "| raw_bytes | (N, 64, 64) | uint8 | first 64 bytes from the IP/ARP header; identifiers, host clocks, "
              "TTL and TCP window zeroed |",
              "| length | (N,) | int16 | packets in the sequence (<= 64); positions past it are zero |",
              "| flow_len | (N,) | int32 | true flow length before truncation |",
              "| label | (N,) | int16 | index into meta.json `fine_classes` |",
              "| shared_label | (N,) | int8 | index into the shared six-class taxonomy (-1 = excluded from transfer) |",
              "| weight | (N,) | float32 | natural flows of this flow's (capture, class, split) / flows written: "
              "weighted metrics on capped splits estimate natural-proportion metrics |",
              "| capture_id | (N,) | int16 | index into meta.json `captures` (analysis only, never a model input) |",
              "", "Load with `spiky.data.NPZFlowDataset(path)`; weights with `spiky.data.dataset.load_weights(path)`. "
              "For cross-dataset tests re-scale the target's header with `spiky.data.normalize.renormalize` to the "
              "training dataset's statistics.", "", "## Splits", ""]
    for d in datasets:
        m = metas[d]
        n = {s: sum(m["class_counts"][s]) for s in SPLITS}
        lines += [f"**{d}**: train {n['train']:,} · val {n['val']:,} · test {n['test']:,} flows; "
                  f"{len(m['fine_classes'])} classes ({', '.join(m['fine_classes'])}). {m.get('split', '')}."
                  + (f" Left out (too few flows): {', '.join(m['excluded_classes'])}." if m.get("excluded_classes")
                     else ""), ""]
    lines += ["## Sources and citation", "", "Derived from public datasets; cite them in any publication:", ""]
    lines += [f"- {CITATIONS.get(d, d)}" for d in datasets]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datasets", nargs="+", default=["edge_iiotset", "ton_iot"])
    ap.add_argument("--processed", default=str(ROOT / "data" / "processed"))
    ap.add_argument("--out", default=str(ROOT / "dist" / "kaggle" / "spiky-nids-shards"))
    ap.add_argument("--kaggle-id", default=None, help="<kaggle-username>/<slug>; written to dataset-metadata.json")
    ap.add_argument("--title", default="Spiky NIDS packet-sequence shards")
    a = ap.parse_args()

    processed, out = Path(a.processed), Path(a.out)
    metas = {}
    for d in a.datasets:
        src = processed / d
        report = validate_dataset(src)
        problems = {k: v for k, v in report.items() if v}
        if problems:
            print(f"[package] {d}: contract validation failed, not packaged: {problems}")
            return 1
        metas[d] = json.loads((src / "meta.json").read_text(encoding="utf-8"))
        if metas[d].get("schema_version") != SCHEMA_VERSION:
            print(f"[package] {d}: schema {metas[d].get('schema_version')} != {SCHEMA_VERSION}; rebuild first")
            return 1
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    files = []
    for d in a.datasets:
        (out / d).mkdir()
        for name in [f"{s}.npz" for s in SPLITS] + ["meta.json"]:
            shutil.copy2(processed / d / name, out / d / name)
            files.append(out / d / name)
        audit = ROOT / "docs" / "reports" / f"{d}_label_audit.md"
        if audit.exists():
            shutil.copy2(audit, out / d / audit.name)
            files.append(out / d / audit.name)
    commit = git("rev-parse", "--short", "HEAD")
    dirty = bool(git("status", "--porcelain", "--", "spiky", "configs", "scripts"))
    (out / "README.md").write_text(readme(a.datasets, metas, commit, dirty), encoding="utf-8")
    (out / "SHA256SUMS").write_text("".join(f"{sha256(f)}  {f.relative_to(out).as_posix()}\n" for f in files),
                                    encoding="utf-8")
    kid = a.kaggle_id or "INSERT-KAGGLE-USERNAME/spiky-nids-shards"
    (out / "dataset-metadata.json").write_text(json.dumps(
        {"title": a.title, "id": kid, "licenses": [{"name": "other"}],
         "subtitle": "Edge-IIoTset and TON_IoT flows as masked packet sequences",
         "description": f"Built {time.strftime('%Y-%m-%d')} from commit {commit or 'unknown'}; see README.md."},
        indent=2), encoding="utf-8")
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"[package] wrote {out} ({size / 2**20:.1f} MB) for {', '.join(a.datasets)}")
    if dirty:
        print("[package] WARNING: spiky/, configs/ or scripts/ have uncommitted changes; commit and push before "
              "training on Kaggle so the code there matches these shards")
    if a.kaggle_id is None:
        print("[package] set --kaggle-id <user>/spiky-nids-shards (or edit dataset-metadata.json) before uploading")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
