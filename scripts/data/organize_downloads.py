"""Watch a download folder and file finished TON_IoT captures into data/raw/ton_iot/pcap/.

The UNSW share only downloads through a browser, one file (or one zip) at a time, into the browser's
download folder. This moves each finished file into the share's own layout:

    data/raw/ton_iot/pcap/normal_attack_pcaps/<Injection_normal|MITM_normal|normal_DDoS|...>/
    data/raw/ton_iot/pcap/normal_pcaps/

Usage:
    python scripts/data/organize_downloads.py --src D:/            # watch until Ctrl+C
    python scripts/data/organize_downloads.py --src D:/ --once     # one pass, then exit

Routing is by the words in the file name (and, for zips, the path inside the zip): "ddos_3", "normal_DDoS_3"
and "DDoS (1)" all go to normal_DDoS. A file is moved only once its size has stopped changing, and only if it
is a capture (pcap/pcapng magic or extension) or a zip. Anything else in --src is left alone. Captures whose
name matches no route go to pcap/_unsorted/ for a human to place.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from spiky.data.pcap import capture_integrity  # noqa: E402

DEST = ROOT / "data" / "raw" / "ton_iot" / "pcap"
CSV_DEST = ROOT / "data" / "raw" / "ton_iot" / "processed"
CSV_NAME = re.compile(r"network_dataset", re.IGNORECASE)   # Processed_Network_dataset/Network_dataset_<n>.csv
LOG = ROOT / "data" / "raw" / "ton_iot" / "organize.log"

ATT = "normal_attack_pcaps"
# word in the name -> folder; the share's folder names, typos included ("runsomware")
ROUTES = {
    "ddos": f"{ATT}/normal_DDoS",
    "dos": f"{ATT}/normal_DoS",
    "injection": f"{ATT}/Injection_normal",
    "mitm": f"{ATT}/MITM_normal",
    "backdoor": f"{ATT}/normal_backdoor",
    "ransomware": f"{ATT}/normal_runsomware",
    "runsomware": f"{ATT}/normal_runsomware",
    "scanning": f"{ATT}/normal_scanning",
    "scan": f"{ATT}/normal_scanning",
    "xss": f"{ATT}/normal_XSS",
    "password": f"{ATT}/password_normal",
}
NORMAL_ONLY = "normal_pcaps"
UNSORTED = "_unsorted"
# items per folder on the share (normal_pcaps counted as listed: 15 items)
EXPECTED = {f"{ATT}/Injection_normal": 4, f"{ATT}/MITM_normal": 4, f"{ATT}/normal_backdoor": 1,
            f"{ATT}/normal_DDoS": 12, f"{ATT}/normal_DoS": 5, f"{ATT}/normal_runsomware": 2,
            f"{ATT}/normal_scanning": 6, f"{ATT}/normal_XSS": 10, f"{ATT}/password_normal": 5,
            NORMAL_ONLY: 15}

PCAP_MAGIC = {b"\xd4\xc3\xb2\xa1", b"\xa1\xb2\xc3\xd4", b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d"}
PCAPNG_MAGIC = b"\x0a\x0d\x0d\x0a"
CAPTURE_EXT = {".pcap", ".pcapng", ".cap"}
PARTIAL_EXT = {".crdownload", ".part", ".tmp", ".partial", ".download"}


def log(msg: str) -> None:
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S}  {msg}"
    print(line, flush=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def route(text: str) -> str | None:
    words = re.findall(r"[a-z]+", text.lower())
    for w in words:  # attack words first: "normal_DDoS_1" is a DDoS capture, not a normal one
        if w in ROUTES:
            return ROUTES[w]
    return NORMAL_ONLY if "normal" in words else None


def magic(p: Path) -> str | None:
    try:
        with p.open("rb") as fh:
            head = fh.read(4)
    except OSError:
        return None
    if head in PCAP_MAGIC:
        return ".pcap"
    if head == PCAPNG_MAGIC:
        return ".pcapng"
    if head[:2] == b"PK":
        return ".zip"
    return None


def is_complete(p: Path) -> tuple[bool, str]:
    """Captures: every record intact. CSVs: ends with a newline (a cut download stops mid-line)."""
    if p.suffix.lower() == ".csv":
        with p.open("rb") as fh:
            fh.seek(max(p.stat().st_size - 1, 0))
            ok = fh.read(1) == b"\n"
        return ok, "complete" if ok else "does not end with a newline (download cut?)"
    ok, _, detail = capture_integrity(p)
    return ok, detail


_said: set[str] = set()
_filed = 0


def log_once(msg: str) -> None:
    """Log a message about a file left in place once, not on every pass."""
    if msg not in _said:
        _said.add(msg)
        log(msg)


def _count_filed() -> None:
    global _filed
    _filed += 1


def place(src: Path, out_dir: Path, name: str) -> Path | None:
    """Move src to out_dir/name. A re-download replaces an incomplete copy; nothing is ever kept twice."""
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / name
    new_ok, new_detail = is_complete(src)
    if target.exists():
        if target.stat().st_size == src.stat().st_size:
            log_once(f"duplicate, left in place: {src}  (already have {target.relative_to(ROOT)})")
            return None
        old_ok, _ = is_complete(target)
        if new_ok and (not old_ok or src.stat().st_size > target.stat().st_size):
            old_mb = target.stat().st_size / 2**20
            target.unlink()
            shutil.move(str(src), str(target))
            _count_filed()
            log(f"REPLACED incomplete copy ({old_mb:.1f} MB) with the complete download: {target.relative_to(ROOT)}")
            return target
        why = f"also incomplete: {new_detail}" if not new_ok else "differs from a complete copy"
        log_once(f"NOT filed, left in place: {src} ({why}; existing {target.relative_to(ROOT)} kept)")
        return None
    if not new_ok:
        log(f"WARNING: {src.name} is incomplete ({new_detail}); filed anyway, download it again")
    shutil.move(str(src), str(target))
    _count_filed()
    return target


def capture_name(p: Path, kind: str) -> str:
    """Strip browser copy markers like ' (1)' and make sure the extension says what the bytes are."""
    stem = re.sub(r"\s*\(\d+\)$", "", p.stem if p.suffix.lower() in CAPTURE_EXT else p.name)
    return stem + (p.suffix.lower() if p.suffix.lower() in CAPTURE_EXT else kind)


def handle_capture(p: Path, kind: str, hint: str = "") -> None:
    folder = route(f"{hint} {p.name}") or UNSORTED
    target = place(p, DEST / folder, capture_name(p, kind))
    if target:
        size = target.stat().st_size / 2**20
        log(f"filed  {p.name}  ->  {target.relative_to(ROOT)}  ({size:.1f} MB)"
            + ("   <-- no route, place by hand" if folder == UNSORTED else ""))


def handle_zip(p: Path) -> None:
    staging = DEST.parent / "_staging" / re.sub(r"\W+", "_", p.stem)
    staging.mkdir(parents=True, exist_ok=True)
    try:
        with zipfile.ZipFile(p) as zf:
            zf.extractall(staging)  # zipfile drops absolute paths and '..' parts
    except zipfile.BadZipFile:
        log(f"bad zip, left in place: {p}")
        return
    found = 0
    for f in sorted(staging.rglob("*")):
        if f.is_file() and (kind := magic(f)) in (".pcap", ".pcapng"):
            handle_capture(f, kind, hint=f"{p.stem} {f.relative_to(staging).as_posix()}")
            found += 1
        elif f.is_file() and f.suffix.lower() == ".csv" and CSV_NAME.search(f.name):
            handle_csv(f)
            found += 1
    archive_dir = DEST.parent / "_archives"
    archive_dir.mkdir(parents=True, exist_ok=True)
    shutil.move(str(p), str(archive_dir / p.name))
    shutil.rmtree(staging, ignore_errors=True)
    log(f"unzipped {p.name}: {found} captures; zip kept in {archive_dir.relative_to(ROOT)} (safe to delete)")


def csv_name(p: Path) -> str:
    return re.sub(r"\s*\(\d+\)$", "", p.stem) + ".csv"


def handle_csv(p: Path) -> None:
    target = place(p, CSV_DEST, csv_name(p))
    if target:
        log(f"filed  {p.name}  ->  {target.relative_to(ROOT)}  ({target.stat().st_size / 2**20:.1f} MB)")


def candidates(src: Path) -> list[Path]:
    out = []
    for p in src.iterdir():
        if not p.is_file() or p.suffix.lower() in PARTIAL_EXT or p.name.startswith("Unconfirmed"):
            continue
        out.append(p)
    return out


def progress() -> str:
    parts = []
    for folder, want in EXPECTED.items():
        d = DEST / folder
        have = sum(1 for f in d.iterdir() if f.is_file()) if d.exists() else 0
        parts.append(f"{folder.split('/')[-1]} {have}/{want}")
    n_csv = len(list(CSV_DEST.glob("*.csv"))) if CSV_DEST.exists() else 0
    parts.append(f"processed CSVs {n_csv}")
    uns = DEST / UNSORTED
    if uns.exists() and any(uns.iterdir()):
        parts.append(f"_unsorted {sum(1 for _ in uns.iterdir())}")
    return "  ".join(parts)


def run(src: Path, interval: float, once: bool) -> None:
    seen: dict[Path, tuple[int, float]] = {}
    log(f"watching {src} -> {DEST.relative_to(ROOT)}  (every {interval:.0f}s)")
    while True:
        filed_before = _filed
        for p in candidates(src):
            try:
                st = p.stat()
            except OSError:
                continue
            sig = (st.st_size, st.st_mtime)
            if not once and seen.get(p) != sig:  # wait one full interval with no change
                seen[p] = sig
                continue
            kind = magic(p)
            is_ton_csv = p.suffix.lower() == ".csv" and CSV_NAME.search(p.name) is not None
            if kind is None and p.suffix.lower() not in CAPTURE_EXT and not is_ton_csv:
                continue  # not ours (other CSVs in the folder are never touched)
            try:
                if is_ton_csv:
                    handle_csv(p)
                elif kind == ".zip":
                    if (route(p.name) is None and "ton" not in p.name.lower() and "pcap" not in p.name.lower()
                            and not CSV_NAME.search(p.name) and "processed" not in p.name.lower()):
                        continue  # some other zip
                    handle_zip(p)
                else:
                    handle_capture(p, kind or p.suffix.lower())
            except PermissionError:
                continue  # still held by the browser; next pass
            seen.pop(p, None)
        if _filed != filed_before:
            log("progress: " + progress())
        if once:
            return
        time.sleep(interval)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=Path("D:/"))
    ap.add_argument("--interval", type=float, default=10.0)
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    if not a.src.is_dir():
        print(f"no such folder: {a.src}", file=sys.stderr)
        return 1
    try:
        run(a.src, a.interval, a.once)
    except KeyboardInterrupt:
        log("stopped; " + progress())
    return 0


if __name__ == "__main__":
    sys.exit(main())
