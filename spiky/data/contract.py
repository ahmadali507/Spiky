"""Data contract v0.1 (DRAFT, owned by Person A, proposed by Person B so modelling can start day 1).

See docs/contracts/data_contract.md for the human-readable version. Anything that changes
here must change there and bump SCHEMA_VERSION.

A *flow* is a sequence of up to L_MAX packets. Each packet is two input groups
(plan Section 2.5):
  * header features  (N_HEADER floats, normalized with train-split statistics)
  * masked raw bytes (BYTES_PER_PACKET uint8, identifying fields already zeroed)
Identifiers (addresses, ports as numbers, IP ID, seq/ack, checksums, timestamps) never
appear in these tensors.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from enum import Enum
from typing import Any

import torch
from torch import Tensor

SCHEMA_VERSION = 2   # v2: TTL, TCP window, host clocks/counters also zeroed in raw bytes (ADR 0007)
L_MAX = 64              # packets per flow fed to the model (flow is closed at L_max)
BYTES_PER_PACKET = 64   # masked bytes from the start of the IP / ARP header


class FeatureKind(str, Enum):
    CONTINUOUS = "continuous"    # magnitude matters -> level / delta spikes
    BINARY = "binary"            # already a spike (0/1)
    CATEGORICAL = "categorical"  # small integer bucket -> one-hot spikes


@dataclass(frozen=True)
class FeatureSpec:
    name: str
    kind: FeatureKind
    n_values: int = 1          # categorical only: number of buckets
    shortcut: bool = False     # testbed-OS shortcut feature (TTL, TCP window); maskable for RQ4
    description: str = ""


# Order is the contract. Plan Section 2.5 says "16" header features but lists 19 fields;
# we keep all 19 listed fields and flag the count for sign-off at H0 (see data_contract.md).
HEADER_FEATURES: tuple[FeatureSpec, ...] = (
    FeatureSpec("pkt_len", FeatureKind.CONTINUOUS, description="frame length, log1p before z-score"),
    FeatureSpec("log_iat", FeatureKind.CONTINUOUS, description="log(1e-6 + inter-arrival s); 0 for packet 1"),
    FeatureSpec("direction", FeatureKind.BINARY, description="1 = same direction as packet 1, 0 = reverse"),
    FeatureSpec("ip_hdr_len", FeatureKind.CONTINUOUS, description="IP header length in bytes (0 for ARP)"),
    FeatureSpec("ttl", FeatureKind.CONTINUOUS, shortcut=True, description="IP TTL (0 for ARP)"),
    FeatureSpec("proto_tcp", FeatureKind.BINARY),
    FeatureSpec("proto_udp", FeatureKind.BINARY),
    FeatureSpec("proto_icmp", FeatureKind.BINARY),
    FeatureSpec("proto_arp", FeatureKind.BINARY),
    FeatureSpec("proto_other", FeatureKind.BINARY),
    FeatureSpec("tcp_window", FeatureKind.CONTINUOUS, shortcut=True, description="log1p TCP window; 0 if not TCP"),
    FeatureSpec("flag_fin", FeatureKind.BINARY),
    FeatureSpec("flag_syn", FeatureKind.BINARY),
    FeatureSpec("flag_rst", FeatureKind.BINARY),
    FeatureSpec("flag_psh", FeatureKind.BINARY),
    FeatureSpec("flag_ack", FeatureKind.BINARY),
    FeatureSpec("flag_urg", FeatureKind.BINARY),
    FeatureSpec("payload_len", FeatureKind.CONTINUOUS, description="L4 payload bytes, log1p before z-score"),
    FeatureSpec("dport_class", FeatureKind.CATEGORICAL, n_values=8,
                description="0 none, 1 web(80/443/8080/8443), 2 dns(53), 3 ssh/telnet(22/23), "
                            "4 mail(25/110/143/465/587/993/995), 5 iot(1883/8883/502/5683/5020), "
                            "6 other <1024, 7 ephemeral >=1024"),
)
N_HEADER = len(HEADER_FEATURES)  # 19
HEADER_INDEX = {f.name: i for i, f in enumerate(HEADER_FEATURES)}


def continuous_indices() -> list[int]:
    return [i for i, f in enumerate(HEADER_FEATURES) if f.kind is FeatureKind.CONTINUOUS]


def binary_indices() -> list[int]:
    return [i for i, f in enumerate(HEADER_FEATURES) if f.kind is FeatureKind.BINARY]


def categorical_specs() -> list[tuple[int, int]]:
    """(index, n_values) for every categorical header feature."""
    return [(i, f.n_values) for i, f in enumerate(HEADER_FEATURES) if f.kind is FeatureKind.CATEGORICAL]


def shortcut_indices() -> list[int]:
    return [i for i, f in enumerate(HEADER_FEATURES) if f.shortcut]


# Shared six-class taxonomy for cross-dataset tests (plan Section 2.5). -1 = excluded.
SHARED_CLASSES: tuple[str, ...] = (
    "benign", "dos_ddos", "recon", "web_injection", "brute_force", "spoofing_mitm",
)


@dataclass
class Batch:
    """One mini-batch of flows. Shapes: B flows, L <= L_MAX packets.

    header   (B, L, N_HEADER) float32  normalized header features (train-split stats)
    raw_bytes(B, L, BYTES_PER_PACKET) uint8
    length   (B,) int64  valid packets in the stored sequence, 1..L
    flow_len (B,) int64  true flow length before truncation (>= length)
    label    (B,) int64  fine class index (dataset label map)
    shared_label (B,) int64  shared taxonomy index, -1 if excluded
    """

    header: Tensor
    raw_bytes: Tensor
    length: Tensor
    flow_len: Tensor
    label: Tensor
    shared_label: Tensor

    @property
    def batch_size(self) -> int:
        return self.header.shape[0]

    @property
    def seq_len(self) -> int:
        return self.header.shape[1]

    def mask(self) -> Tensor:
        """(B, L) bool, True where a packet exists."""
        ar = torch.arange(self.seq_len, device=self.length.device)
        return ar[None, :] < self.length[:, None]

    def to(self, device: torch.device | str, non_blocking: bool = False) -> Batch:
        return Batch(**{f.name: getattr(self, f.name).to(device, non_blocking=non_blocking)
                        for f in fields(self)})

    def packet(self, t: int) -> Packet:
        """Packet t (0-based) of every flow in the batch, for the streaming `step` interface."""
        return Packet(header=self.header[:, t], raw_bytes=self.raw_bytes[:, t],
                      t=torch.full_like(self.length, t))

    def validate(self) -> None:
        B, L, F = self.header.shape
        assert F == N_HEADER, f"header has {F} features, contract says {N_HEADER}"
        assert L <= L_MAX
        assert self.raw_bytes.shape == (B, L, BYTES_PER_PACKET), self.raw_bytes.shape
        assert self.raw_bytes.dtype == torch.uint8
        assert self.length.min() >= 1 and self.length.max() <= L
        assert bool((self.flow_len >= self.length).all())
        assert not torch.isnan(self.header).any(), "NaN in header features"


@dataclass
class Packet:
    """One packet for every flow in a batch (the unit of the `step` interface).

    header    (B, N_HEADER) float32
    raw_bytes (B, BYTES_PER_PACKET) uint8
    t         (B,) int64, 0-based packet index inside the flow
    """

    header: Tensor
    raw_bytes: Tensor
    t: Tensor

    def to(self, device: torch.device | str) -> Packet:
        return Packet(self.header.to(device), self.raw_bytes.to(device), self.t.to(device))


def as_dict(obj: Any) -> dict[str, Any]:
    return {f.name: getattr(obj, f.name) for f in fields(obj)}
