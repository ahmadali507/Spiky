"""Download selected CIC-IoT2023 PCAP chunks from the official server (plan 2.1: 3-5 chunks per class).

    python scripts/data/download_cic_iot2023.py --dry-run
    python scripts/data/download_cic_iot2023.py --chunks-per-class 4 --out data/raw/cic_iot2023/PCAP

The server is a plain HTTP directory listing; this script walks it, picks the first N chunks per
leaf folder (one leaf == one attack) and downloads them with resume-by-size. Start it on day 1:
it is the longest lead item in the plan. Use --classes to restrict to a few attack folders.
"""

from __future__ import annotations

import argparse
import re
import sys
import urllib.request
from pathlib import Path

BASE = "http://cicresearch.ca/IOTDataset/CIC_IOT_Dataset2023/Dataset/PCAP/"
HREF = re.compile(r'href="([^"?/][^"]*)"')


def listing(url: str) -> list[str]:
    with urllib.request.urlopen(url, timeout=60) as r:  # noqa: S310
        html = r.read().decode("utf-8", "replace")
    return [h for h in HREF.findall(html) if not h.startswith("..")]


def walk(url: str, depth: int = 0, max_depth: int = 4) -> dict[str, list[str]]:
    """Return {leaf folder url: [pcap urls]}."""
    out: dict[str, list[str]] = {}
    entries = listing(url)
    pcaps = [url + e for e in entries if e.lower().endswith((".pcap", ".pcapng"))]
    if pcaps:
        out[url] = sorted(pcaps)
    if depth < max_depth:
        for e in entries:
            if e.endswith("/"):
                out.update(walk(url + e, depth + 1, max_depth))
    return out


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310
        size = int(r.headers.get("Content-Length", "0"))
    if dest.exists() and size and dest.stat().st_size == size:
        print(f"  skip  {dest.name} ({size / 1e6:.1f} MB, complete)")
        return
    print(f"  get   {dest.name} ({size / 1e6:.1f} MB)")
    with urllib.request.urlopen(url, timeout=120) as r, open(dest, "wb") as f:  # noqa: S310
        while chunk := r.read(1 << 20):
            f.write(chunk)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="data/raw/cic_iot2023/PCAP")
    ap.add_argument("--chunks-per-class", type=int, default=4)
    ap.add_argument("--classes", nargs="*", default=None, help="substrings of attack folder names to keep")
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    tree = walk(a.base)
    total = 0
    for folder, pcaps in sorted(tree.items()):
        rel = folder[len(a.base):]
        if a.classes and not any(c.lower() in rel.lower() for c in a.classes):
            continue
        chosen = pcaps[: a.chunks_per_class]
        print(f"{rel or '/'}: {len(pcaps)} chunks, taking {len(chosen)}")
        for url in chosen:
            total += 1
            if not a.dry_run:
                download(url, Path(a.out) / rel / url.rsplit("/", 1)[-1])
    print(f"{'would download' if a.dry_run else 'downloaded'} {total} chunks")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
