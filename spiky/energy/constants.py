"""Energy constants (Horowitz, ISSCC 2014, 45 nm) and the two accounting conventions (plan 6.1).

A. FP32 convention (comparable with Spike-Driven Transformer and SpikeMamba):
       E = sum(MACs) * 4.6 pJ + sum(SOPs) * 0.9 pJ
B. INT8 headline: E_MAC = 0.2 + 0.1 = 0.3 pJ (8-bit multiply, 32-bit accumulate), E_AC = 0.1 pJ,
   for both the spiking student and the INT8 conventional Mamba.

All energies are *estimates* from operation counts, never measurements; say so in the paper.
"""

from __future__ import annotations

from dataclasses import dataclass

HOROWITZ_PJ = {
    "fp32_mul": 3.7, "fp32_add": 0.9, "fp32_mac": 4.6,
    "int8_mul": 0.2, "int8_add": 0.03,
    "int32_add": 0.1, "int32_mul": 3.1,
    "sram_8kb_64bit_read": 10.0,
    "dram_access_lo": 1300.0, "dram_access_hi": 2600.0,
}


@dataclass(frozen=True)
class Convention:
    name: str
    e_mac_pj: float   # one multiply-accumulate (non-spiking path)
    e_ac_pj: float    # one accumulate driven by a spike (synaptic operation)


CONVENTIONS = {
    "fp32": Convention("fp32", e_mac_pj=HOROWITZ_PJ["fp32_mac"], e_ac_pj=HOROWITZ_PJ["fp32_add"]),
    "int8": Convention("int8", e_mac_pj=HOROWITZ_PJ["int8_mul"] + HOROWITZ_PJ["int32_add"],
                       e_ac_pj=HOROWITZ_PJ["int32_add"]),
}


def energy_pj(macs: float, sops: float, convention: str = "int8") -> float:
    c = CONVENTIONS[convention]
    return macs * c.e_mac_pj + sops * c.e_ac_pj


def memory_estimate_pj(weight_bytes: int, state_bytes: int, n_packets: int, bytes_per_read: int = 8) -> float:
    """Plan 6.1: weights read once per packet from SRAM, state read and written per packet."""
    reads = (weight_bytes + 2 * state_bytes) / bytes_per_read
    return reads * n_packets * HOROWITZ_PJ["sram_8kb_64bit_read"]
