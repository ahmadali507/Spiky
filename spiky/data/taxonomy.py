"""Shared six-class taxonomy for cross-dataset tests (plan Section 2.5, table "Shared taxonomy").

Index order of `shared_label`: 0 benign, 1 dos_ddos, 2 recon, 3 web_injection, 4 brute_force,
5 spoofing_mitm; -1 = excluded from transfer (Mirai, backdoor, ransomware).

Fine-class strings follow each dataset's files. The CIC-IoT2023 strings must be confirmed
against its CSV label column during Phase 1 (plan): `shared_index` raises KeyError for an
unknown name instead of guessing, so an unconfirmed string fails loudly in the build script.
"""

from __future__ import annotations

from spiky.data.contract import SHARED_CLASSES

SHARED_INDEX = {name: i for i, name in enumerate(SHARED_CLASSES)}
EXCLUDED = -1

# exact names (case-insensitive) -> shared class
_EXACT: dict[str, dict[str, str | None]] = {
    "cic_iot2023": {
        "benign": "benign",
        "sqlinjection": "web_injection", "commandinjection": "web_injection", "xss": "web_injection",
        "uploading": "web_injection", "uploading_attack": "web_injection", "backdoor_malware": "web_injection",
        "browserhijacking": "web_injection",
        "dictionarybruteforce": "brute_force",
        "dns_spoofing": "spoofing_mitm", "mitm-arpspoofing": "spoofing_mitm",
    },
    "ton_iot": {
        "normal": "benign", "dos": "dos_ddos", "ddos": "dos_ddos", "scanning": "recon",
        "injection": "web_injection", "xss": "web_injection", "password": "brute_force", "mitm": "spoofing_mitm",
        "backdoor": None, "ransomware": None,
    },
    "edge_iiotset": {
        "normal": "benign",
        "ddos_udp": "dos_ddos", "ddos_icmp": "dos_ddos", "ddos_tcp_syn": "dos_ddos", "ddos_tcp": "dos_ddos",
        "ddos_http": "dos_ddos",
        "port_scanning": "recon", "os_fingerprinting": "recon", "vulnerability_scanner": "recon",
        "sql_injection": "web_injection", "xss": "web_injection", "uploading": "web_injection",
        "password": "brute_force",
        "mitm": "spoofing_mitm",
        "backdoor": None, "ransomware": None,
    },
}

# prefix rules (case-insensitive), checked after exact names
_PREFIX: dict[str, list[tuple[str, str | None]]] = {
    "cic_iot2023": [("ddos-", "dos_ddos"), ("dos-", "dos_ddos"), ("recon-", "recon"), ("mirai-", None)],
    "ton_iot": [],
    "edge_iiotset": [("ddos_", "dos_ddos")],
}

DATASETS = tuple(_EXACT)


def shared_class(dataset: str, fine_name: str) -> str | None:
    """Shared class name for a dataset's fine class; None if excluded from transfer."""
    if dataset not in _EXACT:
        raise KeyError(f"unknown dataset {dataset!r}; known: {DATASETS}")
    key = fine_name.strip().lower()
    if key in _EXACT[dataset]:
        return _EXACT[dataset][key]
    for prefix, shared in _PREFIX[dataset]:
        if key.startswith(prefix):
            return shared
    raise KeyError(f"{dataset}: fine class {fine_name!r} is not in the taxonomy map; "
                   f"confirm the string against the dataset's CSV and add it to spiky/data/taxonomy.py")


def shared_index(dataset: str, fine_name: str) -> int:
    s = shared_class(dataset, fine_name)
    return EXCLUDED if s is None else SHARED_INDEX[s]


def fine_to_shared_map(dataset: str, fine_classes: list[str]) -> dict[str, str]:
    """meta.json `fine_to_shared`: fine name -> shared name or "excluded"."""
    return {f: (shared_class(dataset, f) or "excluded") for f in fine_classes}
