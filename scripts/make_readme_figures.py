"""Generate the README banner: two monotone SVGs (light and dark), text only, no scripts.

Run: python scripts/make_readme_figures.py
"""

from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "docs" / "assets"
SANS = "ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"


def banner(ink: str, faint: str) -> str:
    w, h = 1200, 230
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">
<title>Spiky: Spiking Mamba for streaming network intrusion detection</title>
<text x="600" y="104" text-anchor="middle" font-family="{SANS}" font-size="84" font-weight="700" letter-spacing="-2" fill="{ink}">Spiky</text>
<line x1="470" y1="130" x2="730" y2="130" stroke="{faint}" stroke-width="1.5" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1">
  <animate attributeName="stroke-dashoffset" from="1" to="0" dur="1.2s" begin="0.2s" fill="freeze"/>
</line>
<text x="600" y="168" text-anchor="middle" font-family="{SANS}" font-size="24" font-weight="500" fill="{ink}" opacity="0">
  Spiking Mamba for streaming network intrusion detection
  <animate attributeName="opacity" from="0" to="1" dur="0.9s" begin="0.8s" fill="freeze"/>
</text>
<text x="600" y="202" text-anchor="middle" font-family="{MONO}" font-size="15" fill="{faint}" opacity="0">
  spikes in  ·  integers inside  ·  a decision after every packet
  <animate attributeName="opacity" from="0" to="1" dur="0.9s" begin="1.4s" fill="freeze"/>
</text>
</svg>
"""


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "banner-light.svg").write_text(banner("#1f2328", "#6e7781"), encoding="utf-8")
    (OUT / "banner-dark.svg").write_text(banner("#e6edf3", "#8b949e"), encoding="utf-8")
    for f in sorted(OUT.glob("*.svg")):
        print(f.name, f.stat().st_size, "bytes")
