"""Fetch and verify the raw captures of Edge-IIoTset and TON_IoT (plan Section 2.1).

    python scripts/data/download_raw.py edge_iiotset            # Kaggle API -> data/raw/edge_iiotset/, unzips
    python scripts/data/download_raw.py ton_iot                 # prints what to fetch by hand (SharePoint share)
    python scripts/data/download_raw.py edge_iiotset ton_iot --verify   # check what is on disk

Nothing under data/ is tracked by git (.gitignore: data/raw/*). CIC-IoT2023 has its own script,
scripts/data/download_cic_iot2023.py.

Edge-IIoTset needs a Kaggle API token: kaggle.com -> Settings -> API -> "Create New Token", save the
file as %USERPROFILE%\\.kaggle\\kaggle.json, or put KAGGLE_API_TOKEN=... (or KAGGLE_USERNAME / KAGGLE_KEY)
in the git-ignored .env at the repo root. The IEEE DataPort
copy needs an IEEE login in a browser and cannot be scripted.

TON_IoT is a OneDrive/SharePoint share that refuses non-browser clients (HTTP 403), so it is a browser
download: open the share, go to "1 Raw datasets" -> "Network datasets", download the pcap archives into
data/raw/ton_iot/pcap/ and the processed network CSV from "2 Processed datasets" into
data/raw/ton_iot/processed/. Skip the Windows, Linux and IoT telemetry folders: not network traffic.
"""

from __future__ import annotations

import argparse
import os
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RAW = REPO / "data" / "raw"

KAGGLE_DATASET = "mohamedamineferrag/edgeiiotset-cyber-security-dataset-of-iot-iiot"
TON_IOT_PAGE = "https://research.unsw.edu.au/projects/toniot-datasets"
TON_IOT_SHARE = ("https://unsw-my.sharepoint.com/:f:/g/personal/z5025758_ad_unsw_edu_au/"
                 "EvBTaetotpdGnW7rJQ8fCvYBh8063CNeY9W33MpRsarJaQ?e=yZlnxW")

PCAP_MAGICS = {b"\xd4\xc3\xb2\xa1", b"\xa1\xb2\xc3\xd4", b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d",
               b"\x0a\x0d\x0d\x0a"}  # pcap LE/BE, nanosecond LE/BE, pcapng


# ---------------------------------------------------------------- Edge-IIoTset (Kaggle)
def load_dotenv(path: Path = REPO / ".env") -> None:
    """KEY=value lines from the git-ignored .env into the environment (no new dependency)."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def kaggle_token_present() -> bool:
    load_dotenv()
    if os.environ.get("KAGGLE_API_TOKEN"):           # kaggle >= 2: access token (Settings -> API)
        return True
    if os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY"):
        return True
    home = Path(os.environ.get("KAGGLE_CONFIG_DIR") or Path.home() / ".kaggle")
    return (home / "kaggle.json").exists()


def download_edge_iiotset(dest: Path, unzip: bool = True) -> int:
    dest.mkdir(parents=True, exist_ok=True)
    if not kaggle_token_present():
        print("[edge_iiotset] no Kaggle API token found.\n"
              "  1. kaggle.com -> Settings -> API -> Create New Token (downloads kaggle.json)\n"
              f"  2. put it at {Path.home() / '.kaggle' / 'kaggle.json'}  (or set KAGGLE_USERNAME / KAGGLE_KEY)\n"
              "  3. re-run this command. The archive is about 1.5 GB.")
        return 2
    try:
        from kaggle.api.kaggle_api_extended import KaggleApi
    except ImportError:
        print("[edge_iiotset] pip install kaggle six   (inside the venv)")
        return 2
    api = KaggleApi()
    api.authenticate()
    print(f"[edge_iiotset] downloading {KAGGLE_DATASET} -> {dest}")
    api.dataset_download_files(KAGGLE_DATASET, path=str(dest), unzip=False, quiet=False)
    zips = sorted(dest.glob("*.zip"))
    if not zips:
        print("[edge_iiotset] no zip arrived; check the Kaggle output above")
        return 1
    if unzip:
        for z in zips:
            print(f"[edge_iiotset] unzipping {z.name} ({z.stat().st_size / 2**30:.2f} GB)")
            with zipfile.ZipFile(z) as zf:
                zf.extractall(dest)
    return 0


# ---------------------------------------------------------------- TON_IoT (browser)
def instructions_ton_iot(dest: Path) -> int:
    (dest / "pcap").mkdir(parents=True, exist_ok=True)
    (dest / "processed").mkdir(parents=True, exist_ok=True)
    print("[ton_iot] the UNSW share is a OneDrive/SharePoint folder; it answers 403 to scripts, so use a browser:\n"
          f"  page:  {TON_IOT_PAGE}\n"
          f"  share: {TON_IOT_SHARE}\n"
          "  take:  '1 Raw datasets' -> 'Network datasets' (pcap archives)      -> " + str(dest / "pcap") + "\n"
          "         '2 Processed datasets' -> network CSV (Network_dataset_*.csv) -> " + str(dest / "processed") + "\n"
          "  skip:  Windows, Linux, IoT/IIoT telemetry folders (not network traffic)\n"
          "  then:  unzip the pcap archives in place and run this script with --verify")
    return 0


# ---------------------------------------------------------------- verification
def is_capture(path: Path) -> bool:
    try:
        with open(path, "rb") as f:
            return f.read(4) in PCAP_MAGICS
    except OSError:
        return False


def verify(name: str, root: Path) -> bool:
    if not root.exists():
        print(f"[{name}] {root} does not exist")
        return False
    caps = [p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in (".pcap", ".pcapng", ".cap")]
    csvs = [p for p in root.rglob("*.csv")]
    zips = [p for p in root.rglob("*.zip")]
    good = [p for p in caps if is_capture(p)]
    bad = [p for p in caps if p not in good]
    sys.path.insert(0, str(REPO))
    from spiky.data.pcap import capture_integrity

    cut = [(p, d) for p in good for ok, _, d in [capture_integrity(p)] if not ok]
    size = sum(p.stat().st_size for p in good) / 2**30
    print(f"[{name}] {len(good)} captures ({size:.2f} GB), {len(csvs)} csv, {len(zips)} zip still packed, "
          f"{len(bad)} files with a bad magic number, {len(cut)} truncated (download stopped early)")
    for p in bad[:10]:
        print(f"    bad: {p.relative_to(root)}")
    for p, d in cut:
        print(f"    TRUNCATED: {p.relative_to(root)}  ({d}) -> download it again")
    folders = sorted({p.parent.relative_to(root).as_posix() for p in good})
    for f in folders[:40]:
        n = sum(1 for p in good if p.parent.relative_to(root).as_posix() == f)
        print(f"    {f or '.'}: {n} capture(s)")
    if len(folders) > 40:
        print(f"    ... {len(folders) - 40} more folders")
    return bool(good) and not bad and not cut


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("datasets", nargs="+", choices=["edge_iiotset", "ton_iot"])
    ap.add_argument("--verify", action="store_true", help="only check what is on disk")
    ap.add_argument("--no-unzip", action="store_true")
    a = ap.parse_args(argv)
    rc = 0
    for name in a.datasets:
        dest = RAW / name
        if a.verify:
            rc |= 0 if verify(name, dest) else 1
        elif name == "edge_iiotset":
            rc |= download_edge_iiotset(dest, unzip=not a.no_unzip)
        else:
            rc |= instructions_ton_iot(dest)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
