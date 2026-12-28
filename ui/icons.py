"""Crisp 1px geometric vector icon buttons painted with QPainter."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QAbstractButton, QWidget

from .theme import Q_INK, Q_MINT, Q_SURFACE_ALT


class VectorIconButton(QAbstractButton):
    """Minimalist 1px stroke vector icon button (pin, min, gear, close)."""

    def __init__(
        self,
        icon_kind: str,
        tooltip: str = "",
        size: int = 24,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._kind = icon_kind
        self._hovered = False
        self._active = False
        self.setFixedSize(size, size)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tooltip)

    def set_active(self, active: bool) -> None:
        if self._active != active:
            self._active = active
            self.update()

    def is_active(self) -> bool:
        return self._active

    def enterEvent(self, event) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        if self._hovered or self._active:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(Q_SURFACE_ALT if not (self._active and self._hovered) else QColor("#E4E2DA"))
            p.drawRoundedRect(rect, 5.0, 5.0)

        stroke_color = Q_MINT if self._active and self._kind == "pin" else Q_INK
        if self._active and self._kind == "gear":
            stroke_color = Q_INK
        pen = QPen(stroke_color, 1.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)

        cx = self.width() / 2.0
        cy = self.height() / 2.0

        if self._kind == "pin":
            p.save()
            p.translate(cx, cy)
            p.rotate(0.0 if self._active else 35.0)
            # Pushpin geometric silhouette
            p.drawLine(QPointF(-3.2, -4.5), QPointF(3.2, -4.5))
            body = QPainterPath()
            body.moveTo(-2.2, -4.5)
            body.lineTo(-2.6, 0.2)
            body.lineTo(-4.0, 1.8)
            body.lineTo(4.0, 1.8)
            body.lineTo(2.6, 0.2)
            body.lineTo(2.2, -4.5)
            if self._active:
                p.setBrush(Q_MINT)
            p.drawPath(body)
            p.drawLine(QPointF(0.0, 1.8), QPointF(0.0, 5.5))
            p.restore()

        elif self._kind == "min":
            p.drawLine(QPointF(cx - 4.5, cy), QPointF(cx + 4.5, cy))

        elif self._kind == "close":
            d = 4.0
            p.drawLine(QPointF(cx - d, cy - d), QPointF(cx + d, cy + d))
            p.drawLine(QPointF(cx + d, cy - d), QPointF(cx - d, cy + d))

        elif self._kind == "gear":
            outer_r = 5.4
            inner_r = 3.9
            teeth = 8
            path = QPainterPath()
            for i in range(teeth * 2):
                angle = (i * math.pi) / teeth - math.pi / 2.0
                r = outer_r if i % 2 == 0 else inner_r
                pt = QPointF(cx + r * math.cos(angle), cy + r * math.sin(angle))
                if i == 0:
                    path.moveTo(pt)
                else:
                    path.lineTo(pt)
            path.closeSubpath()
            p.drawPath(path)
            if self._active:
                p.setBrush(Q_INK)
            p.drawEllipse(QPointF(cx, cy), 1.8, 1.8)

        p.end()
