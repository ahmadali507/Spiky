"""TON_IoT labelling: join each flow to the official processed network CSV (plan 2.3), with a fallback.

Layout (UNSW share, filed by scripts/data/organize_downloads.py):
    data/raw/ton_iot/pcap/normal_attack_pcaps/<Injection_normal|MITM_normal|normal_DDoS|...>/*.pcap
    data/raw/ton_iot/pcap/normal_pcaps/*.pcap
    data/raw/ton_iot/processed/*.csv        (Processed_datasets / Processed_Network_dataset, Zeek conn rows)

Primary rule (plan): match the flow to a CSV row on protocol + endpoints (+ ports for TCP/UDP) with
start times within window_s (1 s); take `type` if `label == 1`, else "normal". The published CSVs store
`ts` in whole seconds (Zeek's start time cut to the second) and start with a UTF-8 BOM; a row stamped t
stands for a start in [t, t + 1), so the window is applied to that interval, and the BOM is stripped.
Fallback, used when no row matches or no CSV is on disk: the capture's folder names its attack type
(the files are named "normal_<attack>" because they hold normal and attack traffic), and a flow is that
attack iff an endpoint is in the attacker range 192.168.1.30-39; otherwise "normal".
  * The range is 192.168.1.30-39, pinned from the captures (12 Dec 2026): the top talkers of every attack
    folder are .30/.31 (injection, password, DDoS, DoS), .32/.36 (XSS), .33/.37 (backdoor), .38/.34 (DDoS).
    No 192.168.159.x address occurs in any capture.
  * MITM is ARP spoofing: in MITM captures an ARP flow is "mitm" iff an endpoint is a spoofing MAC, one that
    claims at least `ARP_SPOOF_MIN_IPS` different sender IPs in the capture's ARP (a host claims its own IP
    only). `arp_claims` finds them in a pre-pass over the capture's ARP frames (Ethernet and Linux cooked
    captures, up to the last complete record). In the four MITM captures three MACs each claim 8-12 IPs,
    the gateway's included (ADR 0007); the earlier rule (MACs seen with an attacker-range IP) missed the
    Linux-cooked captures, whose frames carry no Ethernet source.
  * Attacker hosts' multicast / broadcast chatter is dropped, not labelled attack.
Every flow carries its rule in the audit reason, so the report shows how many flows each rule labelled.
Audit target from the plan: CSV match rate > 90%.
"""

from __future__ import annotations

import bisect
import hashlib
import ipaddress
import json
import socket
import time
from collections import Counter
from pathlib import Path

from spiky.data.flows.builder import ClosedFlow
from spiky.data.labels.base import CaptureInfo
from spiky.data.pcap.reader import PROTO_ARP, PROTO_TCP, PROTO_UDP, _mac

ARP_SPOOF_MIN_IPS = 3
FINE_CLASSES = ["normal", "scanning", "dos", "ddos", "ransomware", "backdoor", "injection", "xss", "password", "mitm"]
ATTACKER_HOSTS = frozenset(f"192.168.1.{i}" for i in range(30, 40))
ATTACKER_RANGE = [ipaddress.ip_address(h) for h in sorted(ATTACKER_HOSTS)]

# share folder -> attack type of the capture ("normal" = no attack in the capture)
FOLDER_TYPES = {
    "injection_normal": "injection", "mitm_normal": "mitm", "normal_backdoor": "backdoor", "normal_ddos": "ddos",
    "normal_dos": "dos", "normal_runsomware": "ransomware", "normal_ransomware": "ransomware",
    "normal_scanning": "scanning", "normal_xss": "xss", "password_normal": "password", "normal_pcaps": "normal",
}
CSV_COLUMNS = ("ts", "src_ip", "src_port", "dst_ip", "dst_port", "proto", "label", "type")
INDEX_VERSION = "1"   # bump when _csv_rows changes what the Parquet index holds


def in_attacker_range(host: str) -> bool:
    return host in ATTACKER_HOSTS


def event_type_of(pcap: Path) -> str:
    for part in reversed(pcap.parts[:-1]):
        t = FOLDER_TYPES.get(part.lower())
        if t is not None:
            return t
    raise KeyError(f"{pcap}: no known TON_IoT folder in its path; expected one of {sorted(FOLDER_TYPES)}")


def captures(raw_dir: str | Path) -> list[CaptureInfo]:
    caps = []
    for p in sorted(Path(raw_dir).rglob("*.pcap")):
        if "_unsorted" in p.parts:
            continue
        t = event_type_of(p)
        # the numbered pcaps of a folder are consecutive chunks of one recording: the split cuts per recording
        rec = p.parent.relative_to(raw_dir).as_posix() if p.is_relative_to(raw_dir) else p.parent.name
        caps.append(CaptureInfo(path=p, dataset="ton_iot", capture_label=None, attacker_hosts=ATTACKER_HOSTS,
                                extra={"event_type": t, "recording": rec}))
    return caps


def _is_background(host: str) -> bool:
    try:
        a = ipaddress.ip_address(host)
    except ValueError:
        return False
    return a.is_multicast or a.is_unspecified or str(a) == "255.255.255.255" or str(a).endswith(".255")


def join_key(proto: str, a: str, pa: int, b: str, pb: int) -> tuple:
    """Direction-free key shared by flows and CSV rows (ports only for TCP/UDP: Zeek puts ICMP type/code there)."""
    if proto in (PROTO_TCP, PROTO_UDP):
        x, y = (a, int(pa)), (b, int(pb))
        return (proto,) + (x + y if x <= y else y + x)
    return (proto,) + ((a, b) if a <= b else (b, a))


def csv_files(processed: str | Path) -> list[Path]:
    p = Path(processed)
    if p.is_file():
        return [p]
    if p.is_dir():
        return sorted(p.rglob("*.csv"))
    return sorted(p.parent.glob(p.name)) if p.parent.is_dir() else []


class TonIoTCsvJoinLabeler:
    fine_classes = FINE_CLASSES

    def __init__(self, processed_csv: str | Path, window_s: float = 1.0, index_dir: str | Path | None = None):
        self.csvs = csv_files(processed_csv)
        self.window_s = float(window_s)
        self.index_dir = Path(index_dir) if index_dir else None
        self._index: dict[tuple, tuple[list[float], list[str]]] = {}
        self._spoofers: dict[str, int] = {}   # spoofing MAC -> sender IPs it claims (MITM captures)
        self.ts_resolution = 0.0   # 1.0 when the CSV timestamps are whole seconds (set in prepare)

    @property
    def has_csv(self) -> bool:
        return bool(self.csvs)

    # --- the CSV rows, as one lazy frame: ts, src_ip, src_port, dst_ip, dst_port, proto, type ----------
    def _csv_rows(self):
        """All CSV rows with the join's semantics applied (BOM stripped, ports parsed, `type` only when
        `label` is 1, else "normal"). Lazy: nothing is read until collect()."""
        import polars as pl

        # One scan per file, columns picked by name: the files do not share one layout (Network_dataset_6
        # has an extra `uid` column after `ts`), so a joint scan would refuse them or misalign columns.
        frames = []
        for c in self.csvs:
            f = pl.scan_csv(str(c), infer_schema_length=0, ignore_errors=True, encoding="utf8-lossy")
            names = f.collect_schema().names()
            clean = {n: n.lstrip("\ufeff").strip() for n in names}
            f = f.rename({n: m for n, m in clean.items() if n != m})
            missing = [k for k in CSV_COLUMNS if k not in clean.values()]
            if missing:
                raise KeyError(f"TON_IoT CSV {Path(c).name} lacks columns {missing}; "
                               f"found {list(clean.values())[:12]}...")
            frames.append(f.select(*CSV_COLUMNS))
        lf = pl.concat(frames, how="vertical")

        def port(c: str):
            return pl.col(c).str.strip_chars().cast(pl.Float64, strict=False).fill_null(0).cast(pl.Int64)

        attack = pl.col("label").str.strip_chars().is_in(["1", "1.0"])
        typ = pl.col("type").str.strip_chars().str.to_lowercase()
        return (lf.select(
            pl.col("ts").str.strip_chars().cast(pl.Float64, strict=False).alias("ts"),
            pl.col("src_ip").str.strip_chars(), port("src_port").alias("src_port"),
            pl.col("dst_ip").str.strip_chars(), port("dst_port").alias("dst_port"),
            pl.col("proto").str.strip_chars().str.to_lowercase().fill_null(""),
            pl.when(attack).then(pl.when(typ.is_null() | (typ == "")).then(pl.lit("normal")).otherwise(typ))
              .otherwise(pl.lit("normal")).alias("type"))
            .filter(pl.col("ts").is_not_null() & pl.col("src_ip").is_not_null() & pl.col("dst_ip").is_not_null()))

    @property
    def index_path(self) -> Path | None:
        """Parquet index of the CSV rows sorted by ts, keyed by the CSV listing (names, sizes, mtimes)."""
        if self.index_dir is None or not self.csvs:
            return None
        listing = json.dumps([(c.name, c.stat().st_size, int(c.stat().st_mtime)) for c in self.csvs])
        key = hashlib.sha256((listing + INDEX_VERSION).encode()).hexdigest()[:12]
        return self.index_dir / f"ton_iot_csv_index_{key}.parquet"

    def build_index(self, log=print) -> Path | None:
        """Read every CSV once and write the sorted Parquet index (called once, before the workers start).
        Without it each capture would re-parse all ~3 GB of CSV to find its own time window."""
        path = self.index_path
        if path is None or path.exists():
            return path
        path.parent.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        df = self._csv_rows().collect().sort("ts")
        tmp = path.with_suffix(".tmp")
        df.write_parquet(tmp, row_group_size=250_000, statistics=True)
        tmp.replace(path)
        log(f"[ton_iot] indexed {len(df):,} CSV rows from {len(self.csvs)} files -> {path} "
            f"({path.stat().st_size / 2**20:.0f} MB, {time.time() - t0:.0f}s)")
        return path

    # --- per-capture hooks, called by the build worker ------------------------------------------------
    def prepare(self, capture: CaptureInfo, t_range: tuple[float, float] | None = None) -> None:
        """Index the CSV rows that fall inside this capture's time range (if any CSV is on disk)."""
        self._index = {}
        self._spoofers = {}
        if capture.extra.get("event_type") == "mitm" and Path(capture.path).exists():
            self._spoofers = {mac: len(ips) for mac, ips in arp_claims(capture.path).items()
                              if len(ips) >= ARP_SPOOF_MIN_IPS}
        if not self.csvs:
            return
        import polars as pl

        path = self.index_path
        lf = pl.scan_parquet(path) if path is not None and path.exists() else self._csv_rows()
        if t_range is not None:
            lo, hi = t_range[0] - self.window_s - 1.0, t_range[1] + self.window_s + 1.0
            lf = lf.filter(pl.col("ts").is_between(lo, hi))
        df = lf.collect()
        tsv = df["ts"]
        self.ts_resolution = 1.0 if len(tsv) and bool((tsv % 1 == 0).all()) else 0.0
        rows: dict[tuple, list[tuple[float, str]]] = {}
        for ts, si, sp, di, dp, proto, t in df.iter_rows():
            rows.setdefault(join_key(proto, si, sp, di, dp), []).append((float(ts), t))
        for key, lst in rows.items():
            lst.sort()
            self._index[key] = ([x[0] for x in lst], [x[1] for x in lst])

    # --- labelling -------------------------------------------------------------------------------------
    def label(self, flow: ClosedFlow, capture: CaptureInfo) -> tuple[str | None, str]:
        if self.csvs and flow.key[0] != PROTO_ARP:
            found = self.lookup(flow)
            if found is not None:
                hit, tie = found
                if hit not in FINE_CLASSES:
                    return None, f"csv type {hit!r} not a fine class"
                # The reason records whether the IP-range rule agrees (the audit's check of the join) and
                # whether equally near rows disagreed (resolved by `lookup`'s tie rule).
                fb, _ = self.fallback(flow, capture)
                head = "csv match (tie)" if tie else "csv match"
                return hit, f"{head}; ip-range agrees" if fb == hit else f"{head}; ip-range said {fb}"
            name, why = self.fallback(flow, capture)
            return name, f"csv: no row; {why}"
        return self.fallback(flow, capture)

    def lookup(self, flow: ClosedFlow) -> tuple[str, bool] | None:
        """(type, tie) of the nearest CSV row on the flow's key, or None. Rows equally near (Zeek's whole-second
        `ts` puts several connections of one 5-tuple in one second) vote: the most frequent type wins, then an
        attack type over "normal", then alphabetical order; `tie` says the nearest rows disagreed."""
        k = flow.key
        entry = self._index.get(join_key(k[0], k[1], k[2], k[3], k[4]))
        if entry is None:
            return None
        ts, types = entry
        res = self.ts_resolution                      # a row stamped t covers starts in [t, t + res)
        i = bisect.bisect_left(ts, flow.start_ts - res - self.window_s)
        near: list[str] = []
        best_d = None
        while i < len(ts) and ts[i] <= flow.start_ts + self.window_s:
            d = max(ts[i] - flow.start_ts, flow.start_ts - (ts[i] + res), 0.0)   # distance to the interval
            if best_d is None or d < best_d - 1e-9:
                near, best_d = [types[i]], d
            elif abs(d - best_d) <= 1e-9:
                near.append(types[i])
            i += 1
        if not near:
            return None
        votes = Counter(near)
        best = min(votes, key=lambda t: (-votes[t], t == "normal", t))
        return best, len(votes) > 1

    def fallback(self, flow: ClosedFlow, capture: CaptureInfo) -> tuple[str | None, str]:
        """Folder type + attacker range (and spoofing MACs for ARP in MITM captures)."""
        event = capture.extra.get("event_type", "normal")
        a, b = flow.endpoints
        if flow.key[0] == PROTO_ARP:
            if event == "mitm" and (a in self._spoofers or b in self._spoofers):
                return "mitm", f"ip-range: arp with a spoofing MAC (claims >= {ARP_SPOOF_MIN_IPS} IPs)"
            return "normal", "ip-range: arp"
        if event == "normal":
            return "normal", "ip-range: normal capture"
        if not (in_attacker_range(a) or in_attacker_range(b)):
            return "normal", "ip-range: no attacker endpoint"
        if _is_background(a) or _is_background(b):
            return None, "ip-range: attacker multicast/broadcast chatter (dropped)"
        return event, "ip-range: attacker endpoint"


def arp_claims(path: str | Path) -> dict[str, set[str]]:
    """Sender MAC -> the sender IPs it claims in the capture's ARP frames (0.0.0.0 probes left out). Reads raw
    frames (Ethernet, Linux cooked) without parsing the rest, and stops at the last complete record of a
    truncated file. ARP endpoints of a flow are these sender / target hardware addresses."""
    import dpkt

    from spiky.data.pcap import capture_integrity
    from spiky.data.pcap.reader import _open

    complete, n_records, _ = capture_integrity(path)
    f, reader, link_type = _open(Path(path))
    off = {dpkt.pcap.DLT_EN10MB: 14, dpkt.pcap.DLT_LINUX_SLL: 16}.get(link_type)
    claims: dict[str, set[str]] = {}
    try:
        for i, (_ts, buf) in enumerate(reader):
            if not complete and i >= n_records:
                break
            if off is None or len(buf) < off + 28 or buf[off - 2:off] != b"\x08\x06":
                continue
            arp = buf[off:off + 28]
            if arp[0:2] != b"\x00\x01" or arp[2:4] != b"\x08\x00" or arp[4] != 6 or arp[5] != 4:
                continue                         # Ethernet / IPv4 ARP only
            spa = arp[14:18]
            if spa != b"\x00\x00\x00\x00":
                claims.setdefault(_mac(arp[8:14]), set()).add(socket.inet_ntoa(spa))
    except dpkt.NeedData:
        pass
    finally:
        f.close()
    return claims


def build_labeler(processed_csv: str | Path, window_s: float = 1.0,
                  index_dir: str | Path | None = None) -> TonIoTCsvJoinLabeler:
    return TonIoTCsvJoinLabeler(processed_csv, window_s, index_dir)
