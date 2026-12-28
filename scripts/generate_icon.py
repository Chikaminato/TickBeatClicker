"""Generate pure vector SVG icon, transparent PNG, and multi-size Windows ICO."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PIL import Image
from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
SVG_PATH = ASSETS_DIR / "icon.svg"
PNG_PATH = ASSETS_DIR / "icon.png"
ICO_PATH = ASSETS_DIR / "icon.ico"

ICO_SIZES = [256, 128, 64, 48, 32, 16]

ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">
  <!-- Warm paper white rounded square background (transparent outside) -->
  <rect x="64" y="64" width="896" height="896" rx="206" ry="206"
        fill="#F7F6F2"/>

  <!-- 3 concentric mint-green ripples radiating from left mouse button center -->
  <g fill="none" stroke="#3BB273" stroke-width="16">
    <circle cx="429" cy="382" r="142" stroke-opacity="0.72"/>
    <circle cx="429" cy="382" r="198" stroke-opacity="0.44"/>
    <circle cx="429" cy="382" r="254" stroke-opacity="0.22"/>
  </g>

  <!-- Top-left solid mint status dot (top-right intentionally empty) -->
  <circle cx="184" cy="184" r="36" fill="#3BB273"/>

  <!-- Mouse body base fill (keeps ripples cleanly behind mouse) -->
  <rect x="346" y="256" width="332" height="532" rx="166" ry="166"
        fill="#F7F6F2"/>

  <!-- Highlighted left mouse button region (exact quarter-arc path, no clip-path needed) -->
  <path d="M 512,256 A 166,166 0 0,0 346,422 L 346,482 L 512,482 Z"
        fill="#3BB273"/>

  <!-- Crisp charcoal mouse dividers & outer outline -->
  <g fill="none" stroke="#181818" stroke-width="24" stroke-linecap="round" stroke-linejoin="round">
    <rect x="346" y="256" width="332" height="532" rx="166" ry="166"/>
    <line x1="346" y1="482" x2="678" y2="482"/>
    <line x1="512" y1="256" x2="512" y2="482"/>
  </g>

  <!-- Centered vertical rounded scroll wheel -->
  <rect x="488" y="324" width="48" height="106" rx="24" ry="24"
        fill="#F7F6F2" stroke="#181818" stroke-width="22"/>

  <!-- Outer frame charcoal thin stroke -->
  <rect x="64" y="64" width="896" height="896" rx="206" ry="206"
        fill="none" stroke="#181818" stroke-width="24"/>
</svg>
"""


def render_svg_to_png(svg_text: str, out_png: Path, size: int = 1024) -> None:
    renderer = QSvgRenderer(QByteArray(svg_text.encode("utf-8")))
    if not renderer.isValid():
        raise RuntimeError("Generated SVG is invalid")

    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)

    painter = QPainter(img)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    renderer.render(painter)
    painter.end()

    if not img.save(str(out_png), "PNG"):
        raise RuntimeError(f"Failed to save {out_png}")


def build_multiframe_ico(src_png: Path, out_ico: Path) -> None:
    base = Image.open(src_png).convert("RGBA")
    frames = [
        base.resize((s, s), Image.Resampling.LANCZOS)
        for s in ICO_SIZES
    ]
    # Save largest frame with explicit multi-size images
    frames[0].save(
        out_ico,
        format="ICO",
        append_images=frames[1:],
        sizes=[(s, s) for s in ICO_SIZES],
    )


def main() -> int:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    SVG_PATH.write_text(ICON_SVG.strip() + "\n", encoding="utf-8")
    render_svg_to_png(ICON_SVG, PNG_PATH, size=1024)
    build_multiframe_ico(PNG_PATH, ICO_PATH)

    # Verify ICO contains all requested sizes
    with Image.open(ICO_PATH) as ico:
        found_sizes = sorted(ico.info.get("sizes", set()), reverse=True)
    print(f"SVG: {SVG_PATH}")
    print(f"PNG: {PNG_PATH}")
    print(f"ICO: {ICO_PATH} ({ICO_PATH.stat().st_size} bytes), sizes={found_sizes}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
