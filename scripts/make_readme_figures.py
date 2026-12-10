"""Generate the animated SVG figures used by README.md.

Plain SVG with SMIL animations and no scripts, so GitHub renders them inside <img> tags.
Run: python scripts/make_readme_figures.py
"""

import math
import random
import xml.dom.minidom
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "docs" / "assets"
OUT.mkdir(parents=True, exist_ok=True)

BG0, BG1 = "#0b1020", "#111a33"
GRID = "#1e2a4a"
TEXT, MUTED, DIM = "#e2e8f0", "#94a3b8", "#64748b"
CYAN, MAG, AMBER, GREEN, RED, VIOLET = "#22d3ee", "#f472b6", "#fbbf24", "#34d399", "#fb7185", "#a78bfa"
SANS = "ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"


def head(w, h, extra_defs=""):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{BG1}"/><stop offset="1" stop-color="{BG0}"/>
  </linearGradient>
  <linearGradient id="title" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{CYAN}"/><stop offset="0.55" stop-color="{MAG}"/><stop offset="1" stop-color="{AMBER}"/>
  </linearGradient>
  <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
    <path d="M40 0H0V40" fill="none" stroke="{GRID}" stroke-width="1" opacity="0.55"/>
  </pattern>
  <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
    <feGaussianBlur stdDeviation="2.2" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">
    <path d="M0 0L10 5L0 10z" fill="{MUTED}"/>
  </marker>
  {extra_defs}
</defs>
<rect width="{w}" height="{h}" rx="18" fill="url(#bg)"/>
<rect width="{w}" height="{h}" rx="18" fill="url(#grid)"/>
"""


def text(x, y, s, size=14, fill=TEXT, anchor="start", family=SANS, weight="normal", extra=""):
    return (
        f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" fill="{fill}" '
        f'text-anchor="{anchor}" font-weight="{weight}" {extra}>{s}</text>\n'
    )


def fade(begin, dur, hold_until, total):
    """Opacity 0 -> 1 at `begin` (seconds), stays until `hold_until`, resets at loop end."""
    k0 = begin / total
    k1 = min((begin + dur) / total, 0.999)
    k2 = min(hold_until / total, 0.9995)
    keys = sorted({0.0, k0, k1, k2, 1.0})
    vals = []
    for k in keys:
        vals.append("0" if k < k1 - 1e-9 else ("1" if k < k2 - 1e-9 else "0"))
    if keys[-1] == 1.0:
        vals[-1] = "0"
    return (
        f'<animate attributeName="opacity" values="{";".join(vals)}" '
        f'keyTimes="{";".join(f"{k:.4f}" for k in keys)}" dur="{total}s" repeatCount="indefinite"/>'
    )


# ----------------------------------------------------------------------------- hero
def hero():
    W, H = 1200, 340
    s = head(W, H)
    s += text(56, 128, "Spiky", 96, "url(#title)", weight="800", extra='letter-spacing="-3"')
    s += text(58, 170, "Spiking Mamba for streaming network intrusion detection", 21, TEXT, weight="600")
    s += text(58, 204, "spikes in  ·  integers inside  ·  a decision after every packet", 15, MUTED, family=MONO)
    # feature chips
    chips = [
        ("selective SSM", CYAN),
        ("shift-leak state", MAG),
        ("per-packet early exit", AMBER),
        ("per-flow energy", GREEN),
    ]
    x = 58
    for label, col in chips:
        w = int(7.6 * len(label)) + 24
        s += f'<rect x="{x}" y="236" width="{w}" height="30" rx="15" fill="{col}" opacity="0.14" stroke="{col}" stroke-opacity="0.6"/>\n'
        s += text(x + w / 2, 256, label, 12, col, anchor="middle", family=MONO, weight="600")
        x += w + 10

    # right panel: packets arriving and the spike raster they cause
    T = 8.0
    px0, dx, ncols = 700, 36, 12
    s += f'<rect x="{px0 - 26}" y="40" width="{ncols * dx + 34}" height="262" rx="14" fill="{BG0}" opacity="0.65" stroke="{GRID}"/>\n'
    s += text(px0 - 12, 66, "packets →", 12, DIM, family=MONO)
    s += text(px0 - 12, 300, "neurons", 12, DIM, family=MONO, extra='transform="rotate(-90 ' + f"{px0 - 12} 300" + ')"')
    rng = random.Random(7)
    rows = 9
    # packet arrival rectangles
    for c in range(ncols):
        x = px0 + c * dx
        t0 = 0.35 + c * 0.45
        col = RED if c == 0 else (AMBER if c in (3, 7) else CYAN)
        s += f'<g opacity="0">{fade(t0, 0.15, T - 0.4, T)}<rect x="{x}" y="78" width="22" height="12" rx="3" fill="{col}" filter="url(#glow)"/></g>\n'
    # raster: first packet fires many (levels), later packets fire few (deltas)
    for c in range(ncols):
        t0 = 0.5 + c * 0.45
        if c == 0:
            p = 0.9
        elif c in (3, 7):
            p = 0.55
        elif c >= 9:
            p = 0.08  # the connection has gone quiet
        else:
            p = 0.28
        for r in range(rows):
            if rng.random() < p:
                x = px0 + c * dx + 10 + rng.uniform(-6, 6)
                y = 108 + r * 20
                col = MAG if c == 0 else (AMBER if c in (3, 7) else CYAN)
                s += (
                    f'<g opacity="0">{fade(t0 + rng.uniform(0, 0.12), 0.08, T - 0.4, T)}'
                    f'<rect x="{x:.1f}" y="{y}" width="2.5" height="14" rx="1" fill="{col}" filter="url(#glow)"/></g>\n'
                )
    # row baselines
    for r in range(rows):
        y = 108 + r * 20 + 7
        s += f'<line x1="{px0 - 4}" y1="{y}" x2="{px0 + ncols * dx}" y2="{y}" stroke="{GRID}" stroke-width="1"/>\n'
    # alert marker at packet 8
    c_alert = 8
    xa = px0 + c_alert * dx + 11
    ta = 0.5 + c_alert * 0.45 + 0.35
    s += (
        f'<g opacity="0">{fade(ta, 0.2, T - 0.4, T)}'
        f'<line x1="{xa}" y1="72" x2="{xa}" y2="292" stroke="{AMBER}" stroke-width="2" stroke-dasharray="4 4"/>'
        f'<rect x="{xa - 70}" y="275" width="140" height="20" rx="10" fill="{AMBER}"/>'
        + text(xa, 289, "p_halt > τ  ·  alert", 11, BG0, anchor="middle", family=MONO, weight="700")
        + "</g>\n"
    )
    # quiet label
    s += (
        f'<g opacity="0">{fade(0.5 + 10 * 0.45, 0.3, T - 0.4, T)}'
        + text(px0 + 11.5 * dx, 66, "quiet", 12, DIM, anchor="middle", family=MONO)
        + "</g>\n"
    )
    s += "</svg>\n"
    (OUT / "hero.svg").write_text(s, encoding="utf-8")


# ----------------------------------------------------------------------------- shift-leak curves
def leak():
    W, H = 1000, 400
    s = head(W, H)
    s += text(40, 44, "One subtraction decides whether the model can remember", 22, TEXT, weight="700")
    s += text(40, 70, "fraction of a packet's contribution still in the state, t packets later", 14, MUTED)
    # plot area
    x0, x1, y0, y1 = 70, 650, 330, 100
    s += f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y0}" stroke="{MUTED}"/>\n<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y1}" stroke="{MUTED}"/>\n'
    for t in (0, 8, 16, 32, 48, 64):
        xx = x0 + (x1 - x0) * t / 64
        s += text(xx, y0 + 20, str(t), 12, DIM, anchor="middle", family=MONO)
        s += f'<line x1="{xx}" y1="{y0}" x2="{xx}" y2="{y0 + 5}" stroke="{MUTED}"/>\n'
    for v in (0, 0.5, 1.0):
        yy = y0 - (y0 - y1) * v
        s += text(x0 - 10, yy + 4, f"{v:g}", 12, DIM, anchor="end", family=MONO)
    s += text((x0 + x1) / 2, y0 + 44, "packets since the input, t", 13, MUTED, anchor="middle")

    def curve(beta, color, width, dash, delay, label=None, label_dy=0, opacity=1.0):
        pts = []
        for t in range(0, 65):
            v = beta**t
            pts.append(f"{x0 + (x1 - x0) * t / 64:.1f},{y0 - (y0 - y1) * v:.1f}")
        d = "M" + " L".join(pts)
        out = (
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" '
            f'stroke-linejoin="round" pathLength="1" stroke-dasharray="{dash if dash else "1 0"}" opacity="{opacity}">'
            f'<animate attributeName="stroke-dashoffset" values="1;0;0;1" keyTimes="0;0.25;0.9;0.9001" dur="9s" begin="{delay}s" repeatCount="indefinite"/>'
            f"</path>\n"
        )
        return out

    # the correct family, beta = 1 - 2^-k
    for i, k in enumerate(range(1, 9)):
        beta = 1 - 2 ** (-k)
        op = 0.45 + 0.55 * i / 7
        s += curve(beta, MAG, 2.4, None, 0.2 + 0.18 * i, opacity=op)
    # stacked labels, never closer than 13 px, anchored to each curve's end point
    prev = None
    for k in range(8, 0, -1):
        beta = 1 - 2 ** (-k)
        op = 0.45 + 0.55 * (k - 1) / 7
        y_end = y0 - (y0 - y1) * beta**64 + 4
        y_lab = y_end if prev is None else max(y_end, prev + 13)
        prev = y_lab
        s += text(x1 + 8, y_lab, f"k={k}  β={beta:.3f}", 11, MAG, family=MONO, extra=f'opacity="{op}"')
    # the wrong family, beta = 2^-k
    for i, k in enumerate((2, 3, 4)):
        beta = 2 ** (-k)
        s += curve(beta, RED, 2.0, None, 0.2 + 0.18 * i, opacity=0.9)
    s += text(x0 + 64, y0 - 14, "← u ≫ k alone, β = 2⁻ᵏ: gone by packet 3", 11, RED, family=MONO)

    # right-hand explanation
    rx = 760
    s += f'<rect x="{rx - 20}" y="96" width="{W - rx - 20}" height="240" rx="14" fill="{BG0}" opacity="0.7" stroke="{GRID}"/>\n'
    s += text(rx, 128, "Spiky", 15, MAG, family=MONO, weight="700")
    s += text(rx, 152, "u ← u − (u ≫ k) + ΔB⊙s", 15, TEXT, family=MONO)
    s += text(rx, 174, "β = 1 − 2⁻ᵏ ∈ [0.5, 0.996]", 13, MAG, family=MONO)
    s += text(rx, 192, "memory 2 … 256 packets, set per packet", 12, MUTED)
    s += f'<line x1="{rx}" y1="212" x2="{W - 50}" y2="212" stroke="{GRID}"/>\n'
    s += text(rx, 240, "naive", 15, RED, family=MONO, weight="700")
    s += text(rx, 264, "u ← (u ≫ k) + ΔB⊙s", 15, TEXT, family=MONO)
    s += text(rx, 286, "β = 2⁻ᵏ ≤ 0.5", 13, RED, family=MONO)
    s += text(rx, 304, "no better than a non-selective model", 12, MUTED)
    s += text(rx, 324, "pinned by tests/test_shift_leak.py", 11, DIM, family=MONO)
    s += "</svg>\n"
    (OUT / "shift_leak.svg").write_text(s, encoding="utf-8")


# ----------------------------------------------------------------------------- block diagram
def pipeline():
    W, H = 1200, 600
    s = head(W, H)

    def box(x, y, w, h, color, title, lines=(), title_size=14):
        out = (
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{color}" fill-opacity="0.10" '
            f'stroke="{color}" stroke-opacity="0.85" stroke-width="1.6"/>\n'
        )
        out += text(x + w / 2, y + 24, title, title_size, color, anchor="middle", family=MONO, weight="700")
        for i, ln in enumerate(lines):
            out += text(x + w / 2, y + 44 + i * 17, ln, 12, MUTED, anchor="middle", family=MONO)
        return out

    def flow(d, color, delay=0.0, dur=3.0, width=1.6):
        """An arrow path plus a glowing pulse travelling along it."""
        out = (
            f'<path d="{d}" fill="none" stroke="{MUTED}" stroke-width="{width}" stroke-opacity="0.7" marker-end="url(#arrow)"/>\n'
            f'<circle r="4.5" fill="{color}" filter="url(#glow)">'
            f'<animateMotion dur="{dur}s" begin="{delay}s" repeatCount="indefinite" path="{d}"/>'
            f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.08;0.9;1" dur="{dur}s" begin="{delay}s" repeatCount="indefinite"/>'
            f"</circle>\n"
        )
        return out

    s += text(40, 40, "The Spiking Mamba block", 22, TEXT, weight="700")
    s += text(
        40,
        64,
        "spikes in, accumulates only on the state path; the 8-bit selectivity generator holds the only multiplies",
        13,
        MUTED,
    )

    # inputs
    s += box(40, 100, 180, 112, DIM, "packet t", ["19 header features", "64 masked bytes", "× 8 bit-planes"])
    s += box(
        300,
        100,
        320,
        112,
        CYAN,
        "HYBRID SPIKE ENCODER",
        ["levels @ t=1 · signed deltas (learned θ)", "arrival spike · native bit spikes", "s_t ∈ {−1, 0, 1}^563"],
    )
    s += flow("M220 156 L300 156", CYAN, 0.0)

    # block frame
    s += f'<rect x="40" y="250" width="1120" height="290" rx="16" fill="none" stroke="{VIOLET}" stroke-opacity="0.6" stroke-dasharray="6 5"/>\n'
    s += text(60, 274, "× 4 layers · d_model 64 · ~130K parameters", 12, VIOLET, family=MONO)

    # encoder down into block
    s += flow("M460 212 L460 250 L460 300", CYAN, 0.5)

    s += box(300, 300, 320, 70, GREEN, "in_proj → causal conv (k=4) → LIF", ["x spikes and gate spikes"])
    s += box(
        300,
        420,
        320,
        90,
        AMBER,
        "SELECTIVITY GENERATOR",
        ["8-bit  Δ_t, B_t, C_t", "the only MACs", "k_t = clamp(round(−log₂(1−e^{Δ_t A})), 1, 8)"],
    )
    s += flow("M380 370 L380 420", AMBER, 1.0, 2.2)

    s += box(680, 300, 320, 70, MAG, "SHIFT-LEAK SCAN", ["u ← u − (u ≫ k_t) + Δ_t B_t ⊙ s_t   INT16"])
    s += flow("M620 335 L680 335", GREEN, 1.0)
    s += flow("M620 465 L650 465 L650 358 L680 358", AMBER, 1.5, 2.4)

    s += box(
        680, 420, 320, 90, GREEN, "READOUT", ["y_t = C_t·u_t + D·s_t", "output LIF (soft reset) ⊙ gate", "out_proj"]
    )
    s += flow("M840 370 L840 420", MAG, 1.6, 2.0)

    # heads
    s += box(1040, 300, 100, 70, TEXT, "ŷ_t", ["logits"])
    s += box(1040, 420, 100, 90, AMBER, "p_halt", ["halting", "head"])
    s += flow("M1000 335 L1040 335", TEXT, 2.3, 2.0)
    s += flow("M1000 465 L1040 465", AMBER, 2.3, 2.0)

    # recurrent state loop on scan box
    s += (
        f'<path d="M980 300 C1010 270 950 262 920 290" fill="none" stroke="{MAG}" stroke-width="1.4" stroke-opacity="0.8" marker-end="url(#arrow)"/>\n'
        + text(1000, 282, "state u, O(1) per flow", 11, MAG, family=MONO)
    )

    # bottom caption
    s += text(
        600,
        575,
        "alert at the first t with p_halt > τ, or at flow end  ·  every model speaks forward(batch) and step(packet, state)",
        13,
        MUTED,
        anchor="middle",
        family=MONO,
    )
    s += "</svg>\n"
    (OUT / "block.svg").write_text(s, encoding="utf-8")


# ----------------------------------------------------------------------------- halting trace
def halting():
    W, H = 1000, 330
    s = head(W, H)
    s += text(40, 44, "A decision after every packet, and a head that says when it is final", 22, TEXT, weight="700")
    x0, x1, y0, y1 = 70, 940, 250, 90
    n = 24
    tau = 0.9
    s += f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y0}" stroke="{MUTED}"/>\n<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y1}" stroke="{MUTED}"/>\n'
    for t in range(1, n + 1, 1):
        xx = x0 + (x1 - x0) * (t - 1) / (n - 1)
        if t in (1, 4, 8, 12, 16, 20, 24):
            s += text(xx, y0 + 30, str(t), 12, DIM, anchor="middle", family=MONO)
    s += text((x0 + x1) / 2, y0 + 52, "packet t", 13, MUTED, anchor="middle")
    for v, lab in ((0, "0"), (tau, "τ = 0.9"), (1, "1")):
        yy = y0 - (y0 - y1) * v
        s += text(x0 - 10, yy + 4, lab, 12, AMBER if v == tau else DIM, anchor="end", family=MONO)
    ytau = y0 - (y0 - y1) * tau
    s += f'<line x1="{x0}" y1="{ytau}" x2="{x1}" y2="{ytau}" stroke="{AMBER}" stroke-dasharray="6 5" stroke-opacity="0.8"/>\n'

    rng = random.Random(3)
    T = 9.0
    # per-packet predicted class markers and p_halt
    p = []
    for t in range(1, n + 1):
        base = 1 / (1 + math.exp(-(t - 7) / 1.4))
        p.append(min(0.985, max(0.02, base + rng.uniform(-0.05, 0.05))))
    alert_t = next(t for t, v in enumerate(p, 1) if v > tau)
    pts = [f"{x0 + (x1 - x0) * (t - 1) / (n - 1):.1f},{y0 - (y0 - y1) * v:.1f}" for t, v in enumerate(p, 1)]
    d = "M" + " L".join(pts)
    s += (
        f'<path d="{d}" fill="none" stroke="{CYAN}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" '
        f'pathLength="1" stroke-dasharray="1" filter="url(#glow)">'
        f'<animate attributeName="stroke-dashoffset" values="1;0;0;1" keyTimes="0;0.45;0.92;0.9201" dur="{T}s" repeatCount="indefinite"/></path>\n'
    )
    # class guesses under the axis: wrong early, right later
    classes = ["benign", "recon", "brute_force"]
    for t in range(1, n + 1):
        xx = x0 + (x1 - x0) * (t - 1) / (n - 1)
        guess = 0 if t <= 2 else (1 if t <= 5 else 2)
        col = (DIM, VIOLET, RED)[guess]
        tt = T * 0.45 * (t - 1) / (n - 1)
        s += (
            f'<g opacity="0">{fade(tt, 0.05, T * 0.92, T)}'
            f'<rect x="{xx - 7}" y="{y0 + 7}" width="14" height="6" rx="2" fill="{col}"/></g>\n'
        )
    legend_x = 720
    for i, (name, col) in enumerate(zip(classes, (DIM, VIOLET, RED), strict=True)):
        s += f'<rect x="{legend_x + i * 90}" y="60" width="14" height="6" rx="2" fill="{col}"/>\n'
        s += text(legend_x + i * 90 + 20, 66, name, 11, MUTED, family=MONO)
    s += text(40, 70, "ŷ_t   per-packet class", 12, MUTED, family=MONO)
    s += text(240, 70, "p_halt(t)   ‘the answer is correct and will stay correct’", 12, CYAN, family=MONO)

    xa = x0 + (x1 - x0) * (alert_t - 1) / (n - 1)
    ta = T * 0.45 * (alert_t - 1) / (n - 1) + 0.15
    s += (
        f'<g opacity="0">{fade(ta, 0.2, T * 0.92, T)}'
        f'<line x1="{xa}" y1="{y1 - 6}" x2="{xa}" y2="{y0}" stroke="{AMBER}" stroke-width="2"/>'
        f'<circle cx="{xa}" cy="{y0 - (y0 - y1) * p[alert_t - 1]:.1f}" r="6" fill="{AMBER}" filter="url(#glow)"/>'
        f'<rect x="{xa + 10}" y="{ytau + 12}" width="250" height="44" rx="10" fill="{AMBER}"/>'
        + text(xa + 22, ytau + 30, f"alert at packet {alert_t} of {n}", 13, BG0, family=MONO, weight="700")
        + text(xa + 22, ytau + 48, "the remaining packets cost nothing", 12, BG0, family=MONO)
        + "</g>\n"
    )
    s += "</svg>\n"
    (OUT / "halting.svg").write_text(s, encoding="utf-8")


if __name__ == "__main__":
    hero()
    leak()
    pipeline()
    halting()
    for f in sorted(OUT.glob("*.svg")):
        xml.dom.minidom.parse(str(f))
        print(f.name, f.stat().st_size, "bytes, well-formed")
