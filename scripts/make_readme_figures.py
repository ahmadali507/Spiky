"""Generate the README banner: one self-contained SVG with its own background (no scripts, SMIL only).

Run: python scripts/make_readme_figures.py
"""

from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "docs" / "assets"
SANS = "ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"

W, H = 1200, 300
INK, FAINT, RULE = "#eef2ff", "#9aa6c4", "#4b5a86"


def banner() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">
<title>Spiky: Spiking Mamba for streaming network intrusion detection</title>
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#101a3a"/><stop offset="0.55" stop-color="#0b1026"/><stop offset="1" stop-color="#070b1a"/>
  </linearGradient>
  <radialGradient id="glow" cx="0.5" cy="0.42" r="0.55">
    <stop offset="0" stop-color="#4f6fff" stop-opacity="0.28"/><stop offset="0.6" stop-color="#4f6fff" stop-opacity="0.06"/>
    <stop offset="1" stop-color="#4f6fff" stop-opacity="0"/>
  </radialGradient>
  <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
    <path d="M40 0H0V40" fill="none" stroke="#ffffff" stroke-opacity="0.045" stroke-width="1"/>
  </pattern>
  <linearGradient id="fade" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{RULE}" stop-opacity="0"/><stop offset="0.5" stop-color="{INK}" stop-opacity="0.9"/>
    <stop offset="1" stop-color="{RULE}" stop-opacity="0"/>
  </linearGradient>
  <clipPath id="round"><rect width="{W}" height="{H}" rx="20"/></clipPath>
</defs>
<g clip-path="url(#round)">
  <rect width="{W}" height="{H}" fill="url(#bg)"/>
  <rect width="{W}" height="{H}" fill="url(#grid)"/>
  <rect width="{W}" height="{H}" fill="url(#glow)"/>
  <!-- a quiet spike train along the bottom edge: the only decoration -->
  <g stroke="{INK}" stroke-opacity="0.35" stroke-width="2" stroke-linecap="round">
    {spikes()}
  </g>
</g>
<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="20" fill="none" stroke="#ffffff" stroke-opacity="0.08"/>
<text x="600" y="128" text-anchor="middle" font-family="{SANS}" font-size="88" font-weight="700" letter-spacing="-2" fill="{INK}">Spiky</text>
<line x1="430" y1="156" x2="770" y2="156" stroke="url(#fade)" stroke-width="1.5" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1">
  <animate attributeName="stroke-dashoffset" from="1" to="0" dur="1.2s" begin="0.2s" fill="freeze"/>
</line>
<text x="600" y="196" text-anchor="middle" font-family="{SANS}" font-size="25" font-weight="500" fill="{INK}" opacity="0">
  Spiking Mamba for streaming network intrusion detection
  <animate attributeName="opacity" from="0" to="1" dur="0.9s" begin="0.8s" fill="freeze"/>
</text>
<text x="600" y="230" text-anchor="middle" font-family="{MONO}" font-size="15" fill="{FAINT}" opacity="0">
  spikes in  ·  integers inside  ·  a decision after every packet
  <animate attributeName="opacity" from="0" to="1" dur="0.9s" begin="1.4s" fill="freeze"/>
</text>
</svg>
"""


def spikes() -> str:
    """Sparse spike ticks on a baseline near the bottom, denser at the left, fading to quiet on the right."""
    import random

    rng = random.Random(11)
    y0 = H - 34
    out = [f'<line x1="40" y1="{y0}" x2="{W - 40}" y2="{y0}" stroke-opacity="0.12"/>']
    x = 48.0
    while x < W - 48:
        p = 0.55 if x < 500 else (0.25 if x < 900 else 0.07)
        if rng.random() < p:
            h = rng.choice((8, 12, 16))
            out.append(f'<line x1="{x:.0f}" y1="{y0}" x2="{x:.0f}" y2="{y0 - h}"/>')
        x += rng.uniform(9, 18)
    return "\n    ".join(out)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "banner.svg").write_text(banner(), encoding="utf-8")
    for stale in ("banner-light.svg", "banner-dark.svg"):
        (OUT / stale).unlink(missing_ok=True)
    print("banner.svg", (OUT / "banner.svg").stat().st_size, "bytes")
