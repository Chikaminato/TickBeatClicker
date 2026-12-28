"""Design tokens for TICK / BEAT paper-white minimalist aesthetic."""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont

# Window geometry
WIN_WIDTH = 280
WIN_HEIGHT = 430

# Exact color palette
BG_PAPER = "#F7F6F2"       # Warm paper white
INK = "#181818"            # Deep charcoal black (text & 1px strokes)
MINT = "#3BB273"           # Mint green accent (ONLY for active dot/btn/ripple/knob)
IDLE_DOT = "#A3A29C"       # Neutral gray for idle status dot
MUTED_TEXT = "#7F7E78"     # Secondary label / hint text
FAINT_TEXT = "#9E9D96"     # Micro footer hint
HAIRLINE = "#DCDAD2"       # Subtle paper divider / inactive tick
SURFACE_ALT = "#EFEDE6"    # Subtle recessed paper surface (no gradients)

Q_BG = QColor(BG_PAPER)
Q_INK = QColor(INK)
Q_MINT = QColor(MINT)
Q_IDLE = QColor(IDLE_DOT)
Q_MUTED = QColor(MUTED_TEXT)
Q_HAIRLINE = QColor(HAIRLINE)
Q_SURFACE_ALT = QColor(SURFACE_ALT)

# Font stacks
MONO_FAMILY = "Cascadia Mono, Consolas, JetBrains Mono, Courier New, monospace"
SANS_FAMILY = "Microsoft YaHei UI, PingFang SC, Noto Sans SC, Segoe UI, sans-serif"


def mono_font(px: int, bold: bool = False) -> QFont:
    font = QFont()
    font.setFamilies(["Cascadia Mono", "Consolas", "JetBrains Mono", "Courier New"])
    font.setPixelSize(px)
    font.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
    font.setStyleHint(QFont.StyleHint.Monospace)
    return font


def sans_font(px: int, bold: bool = False) -> QFont:
    font = QFont()
    font.setFamilies(["Microsoft YaHei UI", "PingFang SC", "Noto Sans SC", "Segoe UI"])
    font.setPixelSize(px)
    font.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
    return font
