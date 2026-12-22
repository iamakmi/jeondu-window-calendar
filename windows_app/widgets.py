"""전두 유니버스 윈도우 달력 — PyQt6 위젯들.

- CharacterClockWidget : 작업 표시줄 자리의 캐릭터 날짜칸 (항상 위, 드래그 이동, 클릭으로 달력 토글)
- PopupCalendar         : 팝업 달력 (음력·공휴일·D-day·할 일·집중 타이머·알림 말풍선·스킨)
- ToastWindow / ToastManager : 알림 말풍선 토스트
"""
from __future__ import annotations

import datetime as _dt
import math
import os
import time

from PyQt6.QtCore import (QDate, QDateTime, QEvent, QPoint, QPointF, QRect, QRectF, QSize, QTime, Qt, QTimer,
                          QSignalBlocker, pyqtSignal)
from PyQt6.QtGui import (QBrush, QColor, QFont, QFontMetrics, QIcon, QPainter, QPainterPath, QPen, QPixmap,
                         QRegion)
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QColorDialog, QDateTimeEdit, QDateEdit,
                             QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QProgressBar,
                             QPushButton, QScrollArea, QSizePolicy, QSpinBox, QToolButton, QVBoxLayout, QWidget)

import calendar_core as core
import jeondu_data
from jeondu_data import CHARACTERS
from theme import app_qss, palette
from store import character_pixmap_path

FONT_FAMILIES = ["Malgun Gothic", "Noto Sans CJK KR", "Apple SD Gothic Neo", "Segoe UI", "sans-serif"]


def font(px: int, bold: bool = False, strike: bool = False) -> QFont:
    f = QFont("Malgun Gothic")
    f.setFamilies(FONT_FAMILIES)
    f.setPixelSize(px)
    f.setBold(bold)
    f.setStrikeOut(strike)
    return f


def repolish(w: QWidget):
    w.style().unpolish(w)
    w.style().polish(w)
    w.update()


def clear_layout(layout):
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            w.setParent(None)
            w.deleteLater()
        elif item.layout() is not None:
            clear_layout(item.layout())


def contain_pixmap(src: QPixmap, size: int) -> QPixmap:
    dpr = 2
    side = size * dpr
    out = QPixmap(side, side)
    out.fill(Qt.GlobalColor.transparent)
    if src.isNull():
        return out
    scaled = src.scaled(side, side, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    p.drawPixmap((side - scaled.width()) // 2, (side - scaled.height()) // 2, scaled)
    p.end()
    out.setDevicePixelRatio(dpr)
    return out


def circle_cover_pixmap(src: QPixmap, size: int) -> QPixmap:
    dpr = 2
    side = size * dpr
    out = QPixmap(side, side)
    out.fill(Qt.GlobalColor.transparent)
    if src.isNull():
        return out
    scaled = src.scaled(side, side, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    path = QPainterPath()
    path.addEllipse(0, 0, side, side)
    p.setClipPath(path)
    p.drawPixmap((side - scaled.width()) // 2, (side - scaled.height()) // 2, scaled)
    p.end()
    out.setDevicePixelRatio(dpr)
    return out


def emoji_pixmap(ch: str, size: int, bg: str | None = None) -> QPixmap:
    dpr = 2
    side = size * dpr
    out = QPixmap(side, side)
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    if bg:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(bg))
        p.drawEllipse(2, 2, side - 4, side - 4)
    f = QFont()
    f.setFamilies(["Segoe UI Emoji", "Noto Color Emoji", "Apple Color Emoji", "Malgun Gothic"])
    f.setPixelSize(int(side * 0.56))
    p.setFont(f)
    p.setPen(QColor("#2a2430"))
    p.drawText(QRect(0, 0, side, side), Qt.AlignmentFlag.AlignCenter, ch)
    p.end()
    out.setDevicePixelRatio(dpr)
    return out


def avatar_pixmap_for(store_data: dict, size: int) -> QPixmap:
    """현재 스킨의 아바타 (원형)."""
    skin = store_data.get("skin", "jeondu")
    if skin == "custom":
        img = store_data.get("custom", {}).get("image")
        if img and os.path.isfile(img):
            return circle_cover_pixmap(QPixmap(img), size)
        return emoji_pixmap("🎨", size)
    return contain_pixmap(QPixmap(character_pixmap_path(skin)), size)


# ══════════════════════════════════════════════════════════════════
#  캐릭터 날짜칸 (작업 표시줄 시계 자리 위젯)
# ══════════════════════════════════════════════════════════════════
class CharacterClockWidget(QWidget):
    clicked = pyqtSignal(bool)      # was_popup_open
    context_menu_requested = pyqtSignal(QPoint)
    moved = pyqtSignal(QPoint)

    def __init__(self, store, parent=None):
        super().__init__(parent)
        self.store = store
        self.pal = palette(store.data["skin"], store.data["custom"], store.data["dark"])
        self.hover = False
        self.popup_open = False
        self._press_global = None
        self._press_origin = None
        self._dragging = False
        self._press_open = False
        self._avatar_cache_key = None
        self._avatar_pm = None

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(46)
        self.refresh()

    # ── 데이터 ──
    def refresh(self):
        self.pal = palette(self.store.data["skin"], self.store.data["custom"], self.store.data["dark"])
        now = _dt.datetime.now()
        today = now.date()
        self.time_text = core.ampm_time(now)
        self.date_text = today.isoformat()
        self.day_text = str(today.day)
        rows = core.sorted_ddays(self.store.data.get("ddays", []), today)
        near = next((r for r in rows if r["diff"] >= 0), None)
        self.dday_text = near["label"] if near else ""
        self.dday_tooltip = f"{near['title']} · {core.fmt_date_ko(near['target'])} ({near['label']})" if near else ""
        self.setFixedWidth(178 if near else 118)
        tip = "전두 유니버스 달력 — 클릭해서 열기 · 드래그로 위치 옮기기"
        if near:
            tip += f"\n⏳ {self.dday_tooltip}"
        self.setToolTip(tip)
        key = (self.store.data["skin"], self.store.data.get("custom", {}).get("image"), 64)
        if key != self._avatar_cache_key:
            pm = avatar_pixmap_for(self.store.data, 64)
            self._avatar_cache_key = key
            self._avatar_pm = pm
        self.update()

    # ── 그리기 ──
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        w, h = self.width(), self.height()
        pal = self.pal

        # 그림자 + 패널
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 42))
        p.drawRoundedRect(QRectF(2, 3, w - 4, h - 4), 13, 13)
        panel_color = QColor(pal["accent_strong"] if (self.hover or self.popup_open) else pal["line_strong"])
        p.setBrush(QColor(pal["panel"]))
        p.setPen(QPen(panel_color, 1.3))
        p.drawRoundedRect(QRectF(1.5, 1.2, w - 3, h - 4.2), 13, 13)

        # 아바타 원
        av_rect = QRectF(6, 6.5, 33, 33)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(pal["tint"]))
        p.drawEllipse(av_rect)
        if self._avatar_pm and not self._avatar_pm.isNull():
            p.save()
            clip = QPainterPath()
            clip.addEllipse(QRectF(7.5, 8, 30, 30))
            p.setClipPath(clip)
            p.drawPixmap(QRectF(7.5, 8, 30, 30), self._avatar_pm, QRectF(0, 0, self._avatar_pm.width(), self._avatar_pm.height()))
            p.restore()
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(pal["accent_strong"]), 1.5))
        p.drawEllipse(av_rect)

        # 날짜 배지
        badge_center = QPointF(35.5, 35.5)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(pal["accent_strong"]))
        p.drawEllipse(badge_center, 8.2, 8.2)
        p.setFont(font(9, True))
        p.setPen(QColor(pal["on_accent"] if not pal["dark"] or pal["is_light_accent"] else "#16161f"))
        if pal["dark"] and pal["is_light_accent"]:
            p.setPen(QColor("#16161f"))
        elif pal["dark"]:
            p.setPen(QColor("#ffffff"))
        p.drawText(QRectF(27, 27, 17, 17), Qt.AlignmentFlag.AlignCenter, self.day_text)

        # 시간 / 날짜
        p.setFont(font(14, True))
        p.setPen(QColor(pal["text"]))
        p.drawText(QRectF(44, 5, 72, 19), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.time_text)
        p.setFont(font(11, False))
        p.setPen(QColor(pal["muted"]))
        p.drawText(QRectF(44, 23, 72, 15), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.date_text)

        # D-day 배지
        if self.dday_text:
            pill = QRectF(w - 58, 12, 50, 22)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(pal["accent"]))
            p.drawRoundedRect(pill, 11, 11)
            p.setFont(font(11, True))
            p.setPen(QColor(pal["on_accent"]))
            p.drawText(pill, Qt.AlignmentFlag.AlignCenter, self.dday_text)
        p.end()

    # ── 마우스 ──
    def enterEvent(self, e):
        self.hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self.hover = False
        self.update()
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._press_global = e.globalPosition().toPoint()
            self._press_origin = self.pos()
            self._dragging = False
            self._press_open = self.popup_open
        elif e.button() == Qt.MouseButton.RightButton:
            self.context_menu_requested.emit(e.globalPosition().toPoint())
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._press_global is None:
            return
        if not (e.buttons() & Qt.MouseButton.LeftButton):
            return
        delta = e.globalPosition().toPoint() - self._press_global
        if not self._dragging and (abs(delta.x()) > 4 or abs(delta.y()) > 4):
            self._dragging = True
        if self._dragging:
            new_pos = self._press_origin + delta
            scr = QApplication.screenAt(self._press_global) or QApplication.primaryScreen()
            if scr:
                ag = scr.availableGeometry()
                x = max(ag.left() - self.width() + 40, min(new_pos.x(), ag.right() - 40))
                y = max(ag.top(), min(new_pos.y(), ag.bottom() - 10))
                self.move(x, y)
            else:
                self.move(new_pos)

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton:
            return
        was_drag = self._dragging
        self._press_global = None
        self._dragging = False
        if was_drag:
            self.moved.emit(self.pos())
        else:
            self.clicked.emit(self._press_open)


# ══════════════════════════════════════════════════════════════════
#  달력 날짜 칸
# ══════════════════════════════════════════════════════════════════
class DayCell(QWidget):
    clicked = pyqtSignal(object)

    def __init__(self, pal: dict, parent=None):
        super().__init__(parent)
        self.pal = pal
        self.data = None
        self.hover = False
        self.setFixedHeight(56)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_palette(self, pal):
        self.pal = pal
        self.update()

    def update_data(self, data):
        self.data = data
        self.setCursor(Qt.CursorShape.PointingHandCursor if data["selectable"] else Qt.CursorShape.ArrowCursor)
        self.setToolTip(data["tooltip"])
        self.update()

    def enterEvent(self, e):
        self.hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self.hover = False
        self.update()
        super().leaveEvent(e)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.data and self.data["selectable"]:
            self.clicked.emit(self.data["date"])
        super().mouseReleaseEvent(e)

    def paintEvent(self, event):
        d = self.data
        if not d:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        pal = self.pal
        w, h = self.width(), self.height()
        rect = QRectF(1, 1, w - 2, h - 2)
        if d["is_today"]:
            p.setPen(QPen(QColor(pal["accent_strong"]), 1.6))
            p.setBrush(QColor(pal["tint"]))
            p.drawRoundedRect(rect, 12, 12)
        elif d["is_selected"]:
            p.setPen(QPen(QColor(pal["accent_strong"]), 1.6))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(rect, 12, 12)
        elif self.hover and d["selectable"]:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(pal["hover_fill"]))
            p.drawRoundedRect(rect, 12, 12)

        if d["is_other"]:
            p.setOpacity(0.40)
        elif not d["selectable"]:
            p.setOpacity(0.55)

        # 날짜 숫자
        cx = w / 2.0
        if d["is_today"]:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(pal["accent"]))
            p.drawEllipse(QPointF(cx, 18), 13, 13)
            p.setPen(QColor(pal["on_accent"]))
            p.setFont(font(14, True))
        else:
            hol = d["holiday"]
            color = pal["text"]
            if d["dow"] == 0 or (hol and hol.get("kind") != "substitute" and hol.get("kind") != "election"):
                color = pal["red"]
            elif d["dow"] == 6:
                color = pal["blue"]
            if d["is_other"]:
                color = pal["muted"]
            p.setPen(QColor(color))
            p.setFont(font(14, True))
        p.drawText(QRectF(0, 4, w, 28), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, str(d["day"]))

        # 음력
        if d["lunar_text"]:
            p.setFont(font(9, False))
            hol = d["holiday"]
            lcolor = pal["muted"]
            if hol and hol.get("kind") in ("substitute", "election"):
                lcolor = pal["orange"]
            p.setPen(QColor(lcolor))
            p.drawText(QRectF(1, 31, w - 2, 12), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, d["lunar_text"])

        # 공휴일 이름
        if d["holiday_short"]:
            p.setFont(font(9, True))
            hol = d["holiday"]
            hcolor = pal["orange"] if hol.get("kind") in ("substitute", "election") else pal["red"]
            p.setPen(QColor(hcolor))
            fm = QFontMetrics(p.font())
            text = fm.elidedText(d["holiday_short"], Qt.TextElideMode.ElideRight, w - 6)
            p.drawText(QRectF(2, 42, w - 4, 12), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, text)

        # D-day 점
        if d["has_dday"] and not d["is_other"]:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(pal["orange"]))
            p.drawEllipse(QPointF(w - 9, 8), 3, 3)
        p.end()


# ══════════════════════════════════════════════════════════════════
#  집중 타이머 링
# ══════════════════════════════════════════════════════════════════
class RingWidget(QWidget):
    def __init__(self, pal, parent=None):
        super().__init__(parent)
        self.pal = pal
        self.remaining = 0
        self.total = 1
        self.caption = "집중 시간"
        self.setFixedSize(118, 118)

    def set_palette(self, pal):
        self.pal = pal
        self.update()

    def set_state(self, remaining: int, total: int, caption: str):
        self.remaining = remaining
        self.total = max(1, total)
        self.caption = caption
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        pal = self.pal
        side = min(self.width(), self.height())
        r = 51.0
        cx = self.width() / 2.0
        cy = self.height() / 2.0
        rect = QRectF(cx - r, cy - r, r * 2, r * 2)
        pen = QPen(QColor(pal["line"]), 9)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(rect)
        frac = max(0.0, min(1.0, self.remaining / self.total))
        if frac > 0.0005:
            pen = QPen(QColor(pal["accent_strong"]), 9)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawArc(rect, 90 * 16, -int(round(360 * 16 * frac)))
        mm = self.remaining // 60
        ss = self.remaining % 60
        p.setPen(QColor(pal["text"]))
        p.setFont(font(25, True))
        p.drawText(QRectF(0, cy - 24, self.width(), 32), Qt.AlignmentFlag.AlignCenter, f"{mm:02d}:{ss:02d}")
        p.setPen(QColor(pal["muted"]))
        p.setFont(font(10, False))
        p.drawText(QRectF(0, cy + 8, self.width(), 16), Qt.AlignmentFlag.AlignCenter, self.caption)
        p.end()


# ══════════════════════════════════════════════════════════════════
#  알림 말풍선 토스트
# ══════════════════════════════════════════════════════════════════
class ToastWindow(QWidget):
    dismissed = pyqtSignal(object)

    def __init__(self, title: str, text: str, pal: dict, avatar_pm: QPixmap):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.title = title
        self.text = text
        self.pal = pal
        self.avatar_pm = avatar_pm
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(400, 72)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.dismiss)
        self._timer.start(7000)

    def show_at(self, x: int, y: int):
        self.move(x, y)
        self.show()
        self.raise_()

    def dismiss(self):
        self._timer.stop()
        self.hide()
        self.dismissed.emit(self)
        self.deleteLater()

    def mouseReleaseEvent(self, e):
        self.dismiss()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        pal = self.pal
        w, h = self.width(), self.height()
        # 그림자
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 36))
        p.drawRoundedRect(QRectF(3, 4, w - 6, h - 8), 17, 17)
        # 말풍선 본체
        p.setBrush(QColor(pal["panel_solid"]))
        p.setPen(QPen(QColor(pal["line_strong"]), 1.2))
        p.drawRoundedRect(QRectF(1.5, 1.5, w - 3, h - 7), 17, 17)
        # 꼬리
        tail = QPainterPath()
        tail.moveTo(26, h - 7)
        tail.lineTo(34, h - 1)
        tail.lineTo(42, h - 7)
        tail.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(pal["panel_solid"]))
        p.drawPath(tail)
        # 아바타
        av = QRectF(12, 14, 42, 42)
        p.setBrush(QColor(pal["tint"]))
        p.drawEllipse(av)
        p.save()
        clip = QPainterPath()
        clip.addEllipse(QRectF(14, 16, 38, 38))
        p.setClipPath(clip)
        p.drawPixmap(QRectF(14, 16, 38, 38), self.avatar_pm, QRectF(0, 0, self.avatar_pm.width(), self.avatar_pm.height()))
        p.restore()
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(pal["accent_strong"]), 1.4))
        p.drawEllipse(av)
        # 글자
        p.setPen(QColor(pal["accent_deep"]))
        p.setFont(font(11, True))
        p.drawText(QRectF(64, 9, w - 100, 16), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.title)
        p.setPen(QColor(pal["text"]))
        p.setFont(font(14, True))
        fm = QFontMetrics(p.font())
        text = fm.elidedText(self.text, Qt.TextElideMode.ElideRight, w - 102)
        p.drawText(QRectF(64, 25, w - 100, 34), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)
        p.setPen(QColor(pal["muted"]))
        p.setFont(font(13, False))
        p.drawText(QRectF(w - 34, 8, 24, 24), Qt.AlignmentFlag.AlignCenter, "✕")
        p.end()


class ToastManager:
    def __init__(self, store):
        self.store = store
        self.toasts: list[ToastWindow] = []

    def show_toast(self, title: str, text: str):
        pal = palette(self.store.data["skin"], self.store.data["custom"], self.store.data["dark"])
        pm = avatar_pixmap_for(self.store.data, 80)
        toast = ToastWindow(title, text, pal, pm)
        toast.dismissed.connect(self._on_dismissed)
        self.toasts = [t for t in self.toasts if t is not None and t.isVisible()]
        self.toasts.insert(0, toast)
        while len(self.toasts) > 3:
            old = self.toasts.pop()
            try:
                old.dismiss()
            except RuntimeError:
                pass
        self._layout_toasts()

    def _layout_toasts(self):
        scr = QApplication.primaryScreen()
        if not scr:
            return
        ag = scr.availableGeometry()
        for i, t in enumerate(self.toasts):
            try:
                if t.isVisible() or t._timer.isActive():
                    x = ag.left() + (ag.width() - t.width()) // 2
                    y = ag.top() + 16 + i * 82
                    t.show_at(x, y)
            except RuntimeError:
                pass

    def _on_dismissed(self, toast):
        self.toasts = [t for t in self.toasts if t is not toast]
        QTimer.singleShot(30, self._layout_toasts)


# ══════════════════════════════════════════════════════════════════
#  팝업 달력
# ══════════════════════════════════════════════════════════════════
class PopupCalendar(QWidget):
    toast_requested = pyqtSignal(str, str)
    changed = pyqtSignal()            # 스킨·다크·D-day 등 변경 → 메인(시계 위젯) 갱신
    reposition_requested = pyqtSignal()

    PANEL_M = 8

    def __init__(self, store):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.store = store
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowTitle("전두 유니버스 달력")
        self.setFixedWidth(440)
        self.pal = palette(store.data["skin"], store.data["custom"], store.data["dark"])

        self.today = _dt.date.today()
        vy, vm = self._clamp_month(self.today.year, self.today.month)
        self.view_y, self.view_m = vy, vm
        self.selected = self.today if core.in_range(self.today) else _dt.date(vy, vm, 15)
        self.editing_dday = None
        self.speech_flash = None  # (text, until_epoch)
        self._loading = False

        # 타이머 상태
        prefs = store.data.get("timerPrefs", {})
        self.timer = {
            "mode": prefs.get("mode", 25), "customMin": int(prefs.get("customMin", 15)),
            "total": 0, "remaining": 0, "running": False, "endAt": 0.0,
        }
        self.init_timer()

        self._build_ui()
        self.apply_theme()
        self.refresh_all()
        self.fit_height()

        self.timer_q = QTimer(self)
        self.timer_q.setInterval(200)
        self.timer_q.timeout.connect(self.tick_timer)
        self.timer_q.start()

        self.second_q = QTimer(self)
        self.second_q.setInterval(1000)
        self.second_q.timeout.connect(self.tick_second)
        self.second_q.start()

    # ── 월 범위 ──
    def _clamp_month(self, y: int, m: int):
        lo, hi = core.month_range()
        idx = max(lo, min(hi, core.month_index(y, m)))
        return idx // 12, idx % 12 + 1

    # ══════════════ UI 구성 ══════════════
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 14, 22, 18)
        root.setSpacing(0)

        # ── 헤더 ──
        self.header = QWidget(self)
        self.header.setObjectName("popupContent")
        hl = QHBoxLayout(self.header)
        hl.setContentsMargins(0, 0, 0, 6)
        hl.setSpacing(2)
        self.prev_btn = QPushButton("‹")
        self.prev_btn.setObjectName("navBtn")
        self.prev_btn.setFixedSize(30, 30)
        self.prev_btn.setToolTip("이전 달")
        self.prev_btn.clicked.connect(lambda: self.shift_month(-1))
        self.next_btn = QPushButton("›")
        self.next_btn.setObjectName("navBtn")
        self.next_btn.setFixedSize(30, 30)
        self.next_btn.setToolTip("다음 달")
        self.next_btn.clicked.connect(lambda: self.shift_month(1))
        title_box = QVBoxLayout()
        title_box.setContentsMargins(4, 0, 0, 0)
        title_box.setSpacing(0)
        self.title_lbl = QLabel("2026년 12월")
        self.title_lbl.setFont(font(18, True))
        self.sub_lbl = QLabel("음력 11월")
        self.sub_lbl.setStyleSheet("font-size: 8pt;")
        self.sub_lbl.setObjectName("muted")
        title_box.addWidget(self.title_lbl)
        title_box.addWidget(self.sub_lbl)
        hl.addWidget(self.prev_btn)
        hl.addLayout(title_box)
        hl.addSpacing(4)
        hl.addWidget(self.next_btn)
        hl.addStretch(1)
        self.dark_btn = QPushButton("☾")
        self.dark_btn.setObjectName("iconBtn")
        self.dark_btn.setToolTip("다크 모드")
        self.dark_btn.setFixedSize(30, 30)
        self.dark_btn.clicked.connect(lambda: self.set_dark(not self.store.data["dark"]))
        self.today_btn = QPushButton("오늘")
        self.today_btn.setObjectName("pillBtn")
        self.today_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.today_btn.clicked.connect(self.go_today)
        self.close_btn = QPushButton("✕")
        self.close_btn.setObjectName("iconBtn")
        self.close_btn.setFixedSize(30, 30)
        self.close_btn.setToolTip("닫기")
        self.close_btn.clicked.connect(self.hide)
        hl.addWidget(self.dark_btn)
        hl.addWidget(self.today_btn)
        hl.addWidget(self.close_btn)
        root.addWidget(self.header)

        # ── 스크롤 본문 ──
        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.content = QWidget()
        self.content.setObjectName("popupContent")
        self.scroll.setWidget(self.content)
        root.addWidget(self.scroll, 1)
        cv = QVBoxLayout(self.content)
        cv.setContentsMargins(0, 2, 6, 2)
        cv.setSpacing(9)

        # ── 캐릭터 말풍선 ──
        hero = QHBoxLayout()
        hero.setSpacing(9)
        self.hero_avatar = QLabel()
        self.hero_avatar.setFixedSize(56, 56)
        self.hero_avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.speech_frame = QFrame()
        self.speech_frame.setObjectName("speech")
        sl = QVBoxLayout(self.speech_frame)
        sl.setContentsMargins(12, 7, 10, 7)
        sl.setSpacing(1)
        self.speech_text = QLabel("")
        self.speech_text.setFont(font(13, True))
        self.speech_text.setWordWrap(True)
        self.speech_meta = QLabel("")
        self.speech_meta.setObjectName("muted")
        self.speech_meta.setStyleSheet("font-size: 8pt;")
        sl.addWidget(self.speech_text)
        sl.addWidget(self.speech_meta)
        hero.addWidget(self.hero_avatar)
        hero.addWidget(self.speech_frame, 1)
        cv.addLayout(hero)

        # ── 요일 ──
        wk = QHBoxLayout()
        wk.setContentsMargins(0, 0, 0, 0)
        wk.setSpacing(0)
        self.wk_labels = []
        for i, d in enumerate(core.DOW_SUN):
            lbl = QLabel(d)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setFont(font(11, True))
            lbl.setStyleSheet(f"color: {self.pal['red'] if i == 0 else (self.pal['blue'] if i == 6 else self.pal['muted'])};")
            wk.addWidget(lbl, 1)
            self.wk_labels.append(lbl)
        cv.addLayout(wk)

        # ── 날짜 그리드 ──
        self.grid_host = QWidget()
        gl = QGridLayout(self.grid_host)
        gl.setContentsMargins(0, 0, 0, 0)
        gl.setHorizontalSpacing(2)
        gl.setVerticalSpacing(1)
        self.cells: list[DayCell] = []
        for i in range(42):
            cell = DayCell(self.pal)
            cell.clicked.connect(self.on_day_clicked)
            gl.addWidget(cell, i // 7, i % 7)
            self.cells.append(cell)
        cv.addWidget(self.grid_host)

        # ── 선택한 날 정보 ──
        self.detail_lbl = QLabel("")
        self.detail_lbl.setObjectName("detail")
        self.detail_lbl.setTextFormat(Qt.TextFormat.RichText)
        self.detail_lbl.setWordWrap(True)
        self.detail_lbl.setContentsMargins(10, 7, 10, 7)
        cv.addWidget(self.detail_lbl)

        # ── 아코디언 섹션 ──
        self.sec = {}
        self._build_dday_section(cv)
        self._build_todo_section(cv)
        self._build_timer_section(cv)
        self._build_alarm_section(cv)
        self._build_skin_section(cv)

        # ── 푸터 ──
        foot = QLabel("음력·공휴일: 한국천문연구원 달력자료 · 2026년 공휴일법 개정 반영 · 전두 유니버스 7남매")
        foot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        foot.setWordWrap(True)
        foot.setStyleSheet("font-size: 7.5pt;")
        foot.setObjectName("muted")
        cv.addWidget(foot)

    def _make_section(self, parent_layout, key: str, icon: str, title: str, badge: str = "", accent_badge: bool = False):
        frame = QFrame()
        frame.setObjectName("acc")
        v = QVBoxLayout(frame)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        head = QPushButton()
        head.setObjectName("accHead")
        head.setCursor(Qt.CursorShape.PointingHandCursor)
        h = QHBoxLayout(head)
        h.setContentsMargins(10, 5, 9, 5)
        h.setSpacing(6)
        ic = QLabel(icon)
        ic.setFont(font(13, False))
        ic.setFixedWidth(20)
        ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ttl = QLabel(title)
        ttl.setObjectName("accTitle")
        badge_lbl = QLabel(badge)
        badge_lbl.setObjectName("accBadgeAccent" if accent_badge else "accBadge")
        chev = QLabel("▾")
        chev.setObjectName("accChev")
        chev.setFixedWidth(14)
        chev.setAlignment(Qt.AlignmentFlag.AlignCenter)
        for w in (ic, ttl, badge_lbl, chev):
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        h.addWidget(ic)
        h.addWidget(ttl)
        h.addStretch(1)
        h.addWidget(badge_lbl)
        h.addWidget(chev)
        v.addWidget(head)
        body = QWidget()
        body.setObjectName("sectionBody")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(10, 2, 10, 10)
        bl.setSpacing(6)
        v.addWidget(body)
        parent_layout.addWidget(frame)
        head.clicked.connect(lambda: self.toggle_section(key))
        self.sec[key] = {"frame": frame, "head": head, "badge": badge_lbl, "chev": chev, "body": body, "layout": bl}
        return bl

    # ── D-day 섹션 ──
    def _build_dday_section(self, cv):
        bl = self._make_section(cv, "dday", "⏳", "D-day", "0")
        self.dday_list_layout = QVBoxLayout()
        self.dday_list_layout.setSpacing(6)
        bl.addLayout(self.dday_list_layout)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.dday_title_edit = QLineEdit()
        self.dday_title_edit.setPlaceholderText("D-day 이름 (예: 시험)")
        self.dday_title_edit.setMaxLength(30)
        self.dday_title_edit.returnPressed.connect(self.add_dday)
        self.dday_date_edit = QDateEdit()
        self.dday_date_edit.setCalendarPopup(True)
        self.dday_date_edit.setDisplayFormat("yyyy-MM-dd")
        self.dday_date_edit.setDateRange(QDate(2026, 1, 1), QDate(2028, 12, 31))
        d7 = _dt.date.today() + _dt.timedelta(days=7)
        if d7 < _dt.date(2026, 1, 1) or d7 > _dt.date(2028, 12, 31):
            d7 = _dt.date(2026, 12, 29)
        self.dday_date_edit.setDate(QDate(d7.year, d7.month, d7.day))
        self.dday_date_edit.setFixedWidth(122)
        add_btn = QPushButton("추가")
        add_btn.setObjectName("btnAdd")
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.clicked.connect(self.add_dday)
        row.addWidget(self.dday_title_edit, 1)
        row.addWidget(self.dday_date_edit)
        row.addWidget(add_btn)
        bl.addLayout(row)

    # ── 오늘 할 일 섹션 ──
    def _build_todo_section(self, cv):
        bl = self._make_section(cv, "todo", "✅", "오늘 할 일", "0/0", accent_badge=True)
        self.todo_bar = QProgressBar()
        self.todo_bar.setObjectName("todoBar")
        self.todo_bar.setTextVisible(False)
        self.todo_bar.setFixedHeight(5)
        self.todo_bar.setRange(0, 1)
        self.todo_bar.setValue(0)
        bl.addWidget(self.todo_bar)
        self.todo_list_layout = QVBoxLayout()
        self.todo_list_layout.setSpacing(6)
        bl.addLayout(self.todo_list_layout)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.todo_input = QLineEdit()
        self.todo_input.setPlaceholderText("할 일을 적고 Enter")
        self.todo_input.setMaxLength(60)
        self.todo_input.returnPressed.connect(self.add_todo)
        add_btn = QPushButton("추가")
        add_btn.setObjectName("btnAdd")
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.clicked.connect(self.add_todo)
        row.addWidget(self.todo_input, 1)
        row.addWidget(add_btn)
        bl.addLayout(row)

    # ── 집중 타이머 섹션 ──
    def _build_timer_section(self, cv):
        bl = self._make_section(cv, "timer", "⏱", "집중 타이머", "25분")
        row = QHBoxLayout()
        row.setSpacing(12)
        self.ring = RingWidget(self.pal)
        row.addWidget(self.ring)
        side = QVBoxLayout()
        side.setSpacing(7)
        chips = QHBoxLayout()
        chips.setSpacing(4)
        self.timer_group = QButtonGroup(self)
        self.timer_group.setExclusive(True)
        self.timer_btns = {}
        for mode, label in ((25, "25분 집중"), (5, "5분 휴식"), ("custom", "직접")):
            b = QPushButton(label)
            b.setObjectName("chip")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda checked=False, m=mode: self.set_timer_mode(m))
            self.timer_group.addButton(b)
            self.timer_btns[mode] = b
            chips.addWidget(b)
        chips.addStretch(1)
        side.addLayout(chips)
        self.custom_row = QWidget()
        cr = QHBoxLayout(self.custom_row)
        cr.setContentsMargins(0, 0, 0, 0)
        cr.setSpacing(6)
        cr.addWidget(QLabel("직접 설정 (분)"))
        self.custom_spin = QSpinBox()
        self.custom_spin.setRange(1, 180)
        self.custom_spin.setFixedWidth(64)
        self.custom_spin.valueChanged.connect(self.on_custom_min)
        cr.addWidget(self.custom_spin)
        cr.addStretch(1)
        side.addWidget(self.custom_row)
        btns = QHBoxLayout()
        btns.setSpacing(6)
        self.timer_toggle = QPushButton("시작")
        self.timer_toggle.setObjectName("btnPrimary")
        self.timer_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.timer_toggle.clicked.connect(self.toggle_timer)
        self.timer_reset = QPushButton("리셋")
        self.timer_reset.setObjectName("btnSmall")
        self.timer_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        self.timer_reset.clicked.connect(self.reset_timer)
        btns.addWidget(self.timer_toggle, 1)
        btns.addWidget(self.timer_reset, 1)
        side.addLayout(btns)
        side.addStretch(1)
        row.addLayout(side, 1)
        bl.addLayout(row)

    # ── 알림 말풍선 섹션 ──
    def _build_alarm_section(self, cv):
        bl = self._make_section(cv, "alarm", "🔔", "알림 말풍선", "0")
        self.alarm_list_layout = QVBoxLayout()
        self.alarm_list_layout.setSpacing(6)
        bl.addLayout(self.alarm_list_layout)
        quick = QHBoxLayout()
        quick.setSpacing(4)
        for mins in (1, 5, 25):
            b = QPushButton(f"+{mins}분")
            b.setObjectName("chip")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda checked=False, m=mins: self.add_quick_alarm(m))
            quick.addWidget(b)
        prev = QPushButton("말풍선 미리보기")
        prev.setObjectName("chip")
        prev.setCursor(Qt.CursorShape.PointingHandCursor)
        prev.clicked.connect(self.preview_toast)
        quick.addWidget(prev)
        quick.addStretch(1)
        bl.addLayout(quick)
        self.alarm_text = QLineEdit()
        self.alarm_text.setPlaceholderText("알림 내용 (예: 물 마시기)")
        self.alarm_text.setMaxLength(60)
        bl.addWidget(self.alarm_text)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.alarm_dt = QDateTimeEdit()
        self.alarm_dt.setCalendarPopup(True)
        self.alarm_dt.setDisplayFormat("yyyy-MM-dd HH:mm")
        dt = _dt.datetime.now() + _dt.timedelta(minutes=10)
        self.alarm_dt.setDateTime(QDateTime(QDate(dt.year, dt.month, dt.day), QTime(dt.hour, dt.minute)))
        add_btn = QPushButton("알림 추가")
        add_btn.setObjectName("btnAdd")
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.clicked.connect(self.add_alarm_from_form)
        row.addWidget(self.alarm_dt, 1)
        row.addWidget(add_btn)
        bl.addLayout(row)

    # ── 꾸미기·스킨 섹션 ──
    def _build_skin_section(self, cv):
        bl = self._make_section(cv, "skin", "🎨", "꾸미기 · 스킨", "전두")
        grid = QGridLayout()
        grid.setHorizontalSpacing(6)
        grid.setVerticalSpacing(6)
        self.skin_group = QButtonGroup(self)
        self.skin_group.setExclusive(True)
        self.skin_btns = {}
        items = [(c["id"], c["name"], c["brain"], character_pixmap_path(c["id"]),
                  f"{c['name']} · {c['brain']} · {c['slogan']} ({c['mbti']})") for c in CHARACTERS]
        items.append(("custom", "내 스킨", "직접 꾸미기", None, "내 스킨 · 배경색·포인트색·사진으로 직접 꾸미기"))
        for i, (cid, name, brain, img_path, tip) in enumerate(items):
            b = QToolButton()
            b.setObjectName("skinCard")
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            if img_path:
                b.setIcon(QIcon(contain_pixmap(QPixmap(img_path), 40)))
            else:
                b.setIcon(QIcon(emoji_pixmap("🎨", 40, self.pal["tint"])))
            b.setIconSize(QSize(40, 40))
            b.setText(f"{name}\n{brain}")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setToolTip(tip)
            b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            b.setMinimumHeight(74)
            b.clicked.connect(lambda checked=False, c=cid: self.on_skin_clicked(c))
            self.skin_group.addButton(b)
            self.skin_btns[cid] = b
            grid.addWidget(b, i // 4, i % 4)
        bl.addLayout(grid)

        self.custom_box = QFrame()
        self.custom_box.setObjectName("customBox")
        cb = QVBoxLayout(self.custom_box)
        cb.setContentsMargins(9, 8, 9, 9)
        cb.setSpacing(7)
        head = QHBoxLayout()
        head.setSpacing(6)
        ct = QLabel("내 스킨")
        ct.setFont(font(12, True))
        head.addWidget(ct)
        head.addStretch(1)
        self.dark_check = QCheckBox("다크 모드")
        self.dark_check.setObjectName("darkCheck")
        self.dark_check.setCursor(Qt.CursorShape.PointingHandCursor)
        self.dark_check.toggled.connect(self.set_dark)
        head.addWidget(self.dark_check)
        cb.addLayout(head)

        row = QHBoxLayout()
        row.setSpacing(6)
        lb = QLabel("배경색")
        lb.setObjectName("muted")
        self.swatch_bg = QPushButton()
        self.swatch_bg.setObjectName("colorSwatch")
        self.swatch_bg.setFixedSize(28, 26)
        self.swatch_bg.setCursor(Qt.CursorShape.PointingHandCursor)
        self.swatch_bg.setToolTip("배경색 고르기")
        self.swatch_bg.clicked.connect(lambda: self.pick_color("bg"))
        la = QLabel("포인트색")
        la.setObjectName("muted")
        self.swatch_accent = QPushButton()
        self.swatch_accent.setObjectName("colorSwatch")
        self.swatch_accent.setFixedSize(28, 26)
        self.swatch_accent.setCursor(Qt.CursorShape.PointingHandCursor)
        self.swatch_accent.setToolTip("포인트색 고르기")
        self.swatch_accent.clicked.connect(lambda: self.pick_color("accent"))
        self.upload_btn = QPushButton("이미지 올리기")
        self.upload_btn.setObjectName("btnSmall")
        self.upload_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.upload_btn.clicked.connect(self.choose_image)
        self.clear_img_btn = QPushButton("이미지 빼기")
        self.clear_img_btn.setObjectName("btnSmall")
        self.clear_img_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_img_btn.clicked.connect(self.clear_image)
        for w in (lb, self.swatch_bg, la, self.swatch_accent, self.upload_btn, self.clear_img_btn):
            row.addWidget(w)
        row.addStretch(1)
        cb.addLayout(row)
        self.custom_hint = QLabel("")
        self.custom_hint.setObjectName("muted")
        self.custom_hint.setWordWrap(True)
        cb.addWidget(self.custom_hint)
        bl.addWidget(self.custom_box)

    # ══════════════ 테마 ══════════════
    def apply_theme(self):
        self.pal = palette(self.store.data["skin"], self.store.data["custom"], self.store.data["dark"])
        pal = self.pal
        self.setStyleSheet(app_qss(pal))
        # 동적 위젯 스타일
        self.speech_frame.setStyleSheet(
            f"QFrame#speech {{ background: {pal['panel_solid']}; border: 1px solid {pal['line']}; border-radius: 14px; }}")
        self.detail_lbl.setStyleSheet(
            f"QLabel#detail {{ background: {pal['panel2']}; border: 1px solid {pal['line']}; border-radius: 12px;"
            f" font-size: 8.5pt; line-height: 130%; }}")
        self.hero_avatar.setStyleSheet(
            f"background: {pal['tint']}; border: 2px solid {pal['accent_strong']}; border-radius: 28px;")
        self.dark_btn.setText("☀" if pal["dark"] else "☾")
        self.dark_btn.setStyleSheet("QPushButton { font-size: 14pt; padding: 0; }")
        for i, lbl in enumerate(self.wk_labels):
            lbl.setStyleSheet(f"color: {pal['red'] if i == 0 else (pal['blue'] if i == 6 else pal['muted'])};")
        # 스킨 카드 / 스와치
        for cid, b in self.skin_btns.items():
            if cid == "custom":
                b.setIcon(QIcon(emoji_pixmap("🎨", 40, pal["tint"])))
        custom = self.store.data["custom"]
        self.swatch_bg.setStyleSheet(f"background: {custom.get('bg', '#FFF1C9')}; border: 1px solid {pal['line_strong']}; border-radius: 8px;")
        self.swatch_accent.setStyleSheet(f"background: {custom.get('accent', '#F5B841')}; border: 1px solid {pal['line_strong']}; border-radius: 8px;")
        # 위젯 갱신
        for cell in self.cells:
            cell.set_palette(pal)
        self.ring.set_palette(pal)
        with QSignalBlocker(self.dark_check):
            self.dark_check.setChecked(bool(pal["dark"]))
        self.update_avatars()
        self.sync_skin_ui()
        self.render_speech()
        self.render_calendar()

    def update_avatars(self):
        pm = avatar_pixmap_for(self.store.data, 52)
        self.hero_avatar.setPixmap(pm)

    def sync_skin_ui(self):
        skin = self.store.data["skin"]
        for cid, b in self.skin_btns.items():
            with QSignalBlocker(b):
                b.setChecked(cid == skin)
        has_img = bool(self.store.data["custom"].get("image") and os.path.isfile(self.store.data["custom"]["image"]))
        self.clear_img_btn.setVisible(has_img)
        active = skin == "custom"
        self.custom_hint.setText(
            "지금 내 스킨이에요! 배경색·포인트색을 바꾸거나 사진을 올리면 바로 적용돼요." if active
            else "배경색과 포인트색을 고르거나 좋아하는 사진을 올려 나만의 스킨을 만들어 보세요. (내 PC에만 저장)")
        self.custom_box.setEnabled(True)
        self.sec["skin"]["badge"].setText(self.pal["name"])

    # ══════════════ 아코디언 ══════════════
    def apply_sections(self):
        collapsed = self.store.data.get("collapsed", {})
        for key, s in self.sec.items():
            closed = bool(collapsed.get(key, False))
            s["body"].setVisible(not closed)
            s["chev"].setText("▾" if closed else "▴")

    def toggle_section(self, key):
        c = self.store.data.setdefault("collapsed", {})
        c[key] = not bool(c.get(key, False))
        self.store.save()
        self.apply_sections()
        self.fit_height()
        self.reposition_requested.emit()

    def fit_height(self, max_h: int | None = None):
        if max_h is None:
            scr = QApplication.primaryScreen()
            avail_h = scr.availableGeometry().height() if scr else 860
            max_h = min(800, avail_h - 26)
        self.content.layout().activate()
        content_h = self.content.sizeHint().height()
        head_h = self.header.sizeHint().height()
        scroll_bar_extra = 10
        total = head_h + content_h + scroll_bar_extra + 14 + 18 + self.PANEL_M * 2 + 4
        h = int(max(440, min(total, max_h)))
        self.resize(440, h)

    # ══════════════ 그리기 (그림자 + 라운드 패널) ══════════════
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pal = self.pal
        m = self.PANEL_M
        w, h = self.width(), self.height()
        # 부드러운 그림자
        for spread, alpha in ((10, 12), (6, 20), (3, 30)):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, alpha))
            p.drawRoundedRect(QRectF(m - spread, m - spread + 5, w - 2 * m + 2 * spread, h - 2 * m + 2 * spread - 3),
                              22 + spread * 0.6, 22 + spread * 0.6)
        panel = QColor(pal["panel"])
        panel.setAlpha(pal["panel_alpha"])
        p.setBrush(panel)
        p.setPen(QPen(QColor(pal["line_strong"]), 1.2))
        p.drawRoundedRect(QRectF(m, m - 2, w - 2 * m, h - 2 * m + 1), 22, 22)
        p.end()

    # ══════════════ 달력 ══════════════
    def shift_month(self, delta: int):
        idx = core.month_index(self.view_y, self.view_m) + delta
        lo, hi = core.month_range()
        if idx < lo or idx > hi:
            return
        self.view_y, self.view_m = idx // 12, idx % 12 + 1
        self.render_calendar()
        self.scroll.verticalScrollBar().setValue(0)

    def go_today(self):
        self.today = _dt.date.today()
        y, m = self._clamp_month(self.today.year, self.today.month)
        self.view_y, self.view_m = y, m
        self.selected = self.today if core.in_range(self.today) else _dt.date(y, m, 15)
        self.render_calendar()
        self.render_speech()
        self.scroll.verticalScrollBar().setValue(0)

    def on_day_clicked(self, d):
        if not core.in_range(d):
            return
        self.selected = d
        if d.year != self.view_y or d.month != self.view_m:
            self.view_y, self.view_m = d.year, d.month
        self.render_calendar()

    def render_calendar(self):
        pal = self.pal
        y, m = self.view_y, self.view_m
        idx = core.month_index(y, m)
        lo, hi = core.month_range()
        self.prev_btn.setEnabled(idx > lo)
        self.next_btn.setEnabled(idx < hi)
        self.title_lbl.setText(f"{y}년 {m}월")
        mid_lunar = core.lunar_for(_dt.date(y, m, 15))
        self.sub_lbl.setText(f"음력 {'윤' if mid_lunar and mid_lunar[2] else ''}{mid_lunar[0]}월" if mid_lunar else "음력 정보 없음")

        first = _dt.date(y, m, 1)
        start = first - _dt.timedelta(days=core.dow_sun(first))
        today = _dt.date.today()
        dday_dates = {item.get("date") for item in self.store.data.get("ddays", [])}
        for i, cell in enumerate(self.cells):
            d = start + _dt.timedelta(days=i)
            other = (d.year != y or d.month != m)
            dow = core.dow_sun(d)
            lhs = core.lunar_for(d)
            hol = core.holiday_for(d)
            sel_ok = core.in_range(d)
            is_today = (d == today)
            is_sel = (d == self.selected)
            lunar_txt = "" if other else core.lunar_short(lhs)
            hol_short = "" if other or not hol else hol["short"]
            aria = f"{d.month}월 {d.day}일 {core.DOW_SUN[dow]}요일"
            if lhs:
                aria += f", {core.lunar_full(lhs)}"
            if hol:
                aria += f", {hol['note']}"
            if is_today:
                aria += ", 오늘"
            if d.isoformat() in dday_dates:
                aria += ", D-day"
            cell.update_data({
                "date": d, "day": d.day, "dow": dow, "lunar_text": lunar_txt, "holiday": hol,
                "holiday_short": hol_short, "is_today": is_today, "is_other": other, "is_selected": is_sel,
                "has_dday": d.isoformat() in dday_dates, "selectable": sel_ok, "tooltip": aria,
            })

        # 선택한 날 정보
        d = self.selected
        bits = [f"<b>{d.year}년 {d.month}월 {d.day}일 ({core.DOW_SUN[core.dow_sun(d)]})</b>"]
        lhs = core.lunar_for(d)
        if lhs:
            bits.append(f"<span style='color:{pal['muted']}'>{core.lunar_full(lhs)}</span>")
        hol = core.holiday_for(d)
        if hol:
            color = pal["orange"] if hol.get("kind") in ("substitute", "election") else pal["red"]
            bits.append(f"<span style='color:{color}; font-weight:700'>● {hol['note']}</span>")
        for item in self.store.data.get("ddays", []):
            if item.get("date") == d.isoformat():
                bits.append(f"<span style='color:{pal['accent_deep']}; font-weight:700'>⏳ {short_escape(item['title'])} "
                            f"{core.dday_label(d)}</span>")
        self.detail_lbl.setText(" &nbsp;·&nbsp; ".join(bits))

    # ══════════════ 말풍선 문구 ══════════════
    def render_speech(self):
        pal = self.pal
        today = _dt.date.today()
        lhs = core.lunar_for(today)
        hol = core.holiday_for(today)
        now = time.time()
        if self.speech_flash and now < self.speech_flash[1]:
            line = self.speech_flash[0]
        else:
            rows = core.sorted_ddays(self.store.data.get("ddays", []), today)
            near = next((r for r in rows if r["diff"] >= 0), None)
            if near and near["diff"] == 0:
                line = f"오늘은 {near['title']} D-DAY! 🎉"
            elif near and near["diff"] <= 30:
                line = f"{near['label']} · {near['title']}! 잊지 않았지?"
            elif hol:
                line = f"오늘은 {hol['name']}! {pal['greeting']}"
            else:
                nh = core.next_holiday_info(today, 10)
                if nh:
                    dd, diff, name = nh
                    line = f"{'내일' if diff == 1 else f'{diff}일 뒤'}는 {name}이에요! {pal['greeting']}"
                else:
                    line = pal["greeting"]
        self.speech_text.setText(line)
        meta = f"{today.month}월 {today.day}일 {core.DOW_SUN[core.dow_sun(today)]}요일"
        if lhs:
            meta += f" · {core.lunar_full(lhs)}"
        self.speech_meta.setText(meta)

    def flash_speech(self, text: str, ms: int = 6000):
        self.speech_flash = (text, time.time() + ms / 1000.0)
        self.render_speech()
        QTimer.singleShot(ms + 60, self._clear_speech_flash)

    def _clear_speech_flash(self):
        self.speech_flash = None
        self.render_speech()

    # ══════════════ D-day ══════════════
    def render_ddays(self):
        pal = self.pal
        clear_layout(self.dday_list_layout)
        today = _dt.date.today()
        rows = core.sorted_ddays(self.store.data.get("ddays", []), today)
        self.sec["dday"]["badge"].setText(str(len(rows)))
        near_id = next((r["id"] for r in rows if r["diff"] >= 0), None)
        if not rows:
            empty = QLabel("아직 D-day가 없어요. 아래에 첫 D-day를 추가해 보세요!")
            empty.setObjectName("empty")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.dday_list_layout.addWidget(empty)
            return
        for r in rows:
            if self.editing_dday == r["id"]:
                frame = QFrame()
                frame.setObjectName("item")
                h = QHBoxLayout(frame)
                h.setContentsMargins(8, 6, 8, 6)
                h.setSpacing(5)
                self.edit_title = QLineEdit(r["title"])
                self.edit_title.setMaxLength(30)
                self.edit_date = QDateEdit()
                self.edit_date.setCalendarPopup(True)
                self.edit_date.setDisplayFormat("yyyy-MM-dd")
                self.edit_date.setDateRange(QDate(2026, 1, 1), QDate(2028, 12, 31))
                t = r["target"]
                self.edit_date.setDate(QDate(t.year, t.month, t.day))
                self.edit_date.setFixedWidth(118)
                save_b = QPushButton("저장")
                save_b.setObjectName("btnPrimary")
                save_b.setCursor(Qt.CursorShape.PointingHandCursor)
                save_b.clicked.connect(lambda checked=False, rid=r["id"]: self.save_edit_dday(rid))
                cancel_b = QPushButton("취소")
                cancel_b.setObjectName("btnSmall")
                cancel_b.setCursor(Qt.CursorShape.PointingHandCursor)
                cancel_b.clicked.connect(self.cancel_edit_dday)
                h.addWidget(self.edit_title, 1)
                h.addWidget(self.edit_date)
                h.addWidget(save_b)
                h.addWidget(cancel_b)
                self.dday_list_layout.addWidget(frame)
                QTimer.singleShot(0, lambda: (self.edit_title.setFocus(), self.edit_title.selectAll()))
                continue
            frame = QFrame()
            frame.setObjectName("item")
            h = QHBoxLayout(frame)
            h.setContentsMargins(8, 6, 6, 6)
            h.setSpacing(6)
            badge = QLabel(r["label"])
            if r["diff"] == 0:
                badge.setObjectName("ddBadgeToday")
            elif r["diff"] < 0:
                badge.setObjectName("ddBadgePast")
            else:
                badge.setObjectName("ddBadge")
            badge.setFixedWidth(48)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            h.addWidget(badge)
            col = QVBoxLayout()
            col.setSpacing(0)
            title_lbl = QLabel(r["title"])
            title_lbl.setObjectName("itemTitle")
            sub_lbl = QLabel(core.fmt_date_ko(r["target"]))
            sub_lbl.setObjectName("itemSub")
            col.addWidget(title_lbl)
            col.addWidget(sub_lbl)
            h.addLayout(col, 1)
            if r["id"] == near_id and r["diff"] > 0:
                tag = QLabel("가장 가까운")
                tag.setObjectName("nearestTag")
                h.addWidget(tag)
            edit_b = QPushButton("✎")
            edit_b.setObjectName("iconBtn")
            edit_b.setToolTip("수정")
            edit_b.setCursor(Qt.CursorShape.PointingHandCursor)
            edit_b.clicked.connect(lambda checked=False, rid=r["id"]: self.start_edit_dday(rid))
            del_b = QPushButton("✕")
            del_b.setObjectName("iconBtn")
            del_b.setToolTip("삭제")
            del_b.setCursor(Qt.CursorShape.PointingHandCursor)
            del_b.clicked.connect(lambda checked=False, rid=r["id"]: self.delete_dday(rid))
            h.addWidget(edit_b)
            h.addWidget(del_b)
            self.dday_list_layout.addWidget(frame)

    def add_dday(self):
        title = self.dday_title_edit.text().strip()
        if not title:
            self.dday_title_edit.setFocus()
            return
        qd = self.dday_date_edit.date()
        d = _dt.date(qd.year(), qd.month(), qd.day())
        if not (core.in_range(d)):
            self.toast_requested.emit("⏳ D-day", "날짜는 2026년 1월 1일 ~ 2028년 12월 31일 안에서 골라 주세요.")
            return
        self.store.data.setdefault("ddays", []).append({"id": uid(), "title": title[:30], "date": d.isoformat()})
        self.dday_title_edit.clear()
        self.store.save()
        self.refresh_all()
        self.fit_height()
        self.reposition_requested.emit()

    def start_edit_dday(self, rid):
        self.editing_dday = rid
        self.render_ddays()
        self.fit_height()

    def cancel_edit_dday(self):
        self.editing_dday = None
        self.render_ddays()
        self.fit_height()

    def save_edit_dday(self, rid):
        title = self.edit_title.text().strip()
        qd = self.edit_date.date()
        d = _dt.date(qd.year(), qd.month(), qd.day())
        if not title:
            self.edit_title.setFocus()
            return
        if not core.in_range(d):
            self.toast_requested.emit("⏳ D-day", "날짜는 2026~2028년 안에서 골라 주세요.")
            return
        for item in self.store.data.get("ddays", []):
            if item.get("id") == rid:
                item["title"] = title[:30]
                item["date"] = d.isoformat()
        self.editing_dday = None
        self.store.save()
        self.refresh_all()
        self.fit_height()

    def delete_dday(self, rid):
        self.store.data["ddays"] = [x for x in self.store.data.get("ddays", []) if x.get("id") != rid]
        if self.editing_dday == rid:
            self.editing_dday = None
        self.store.save()
        self.refresh_all()
        self.fit_height()

    # ══════════════ 오늘 할 일 ══════════════
    def render_todos(self):
        clear_layout(self.todo_list_layout)
        todos = self.store.today_todos()
        done = sum(1 for t in todos if t.get("done"))
        total = len(todos)
        self.sec["todo"]["badge"].setText(f"{done}/{total}")
        self.todo_bar.setRange(0, max(1, total))
        self.todo_bar.setValue(done)
        if not todos:
            empty = QLabel("오늘 할 일이 없어요. 할 일을 적고 Enter!")
            empty.setObjectName("empty")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.todo_list_layout.addWidget(empty)
            return
        for t in todos:
            frame = QFrame()
            frame.setObjectName("item")
            h = QHBoxLayout(frame)
            h.setContentsMargins(8, 6, 6, 6)
            h.setSpacing(8)
            check = QPushButton("✓")
            check.setObjectName("todoCheck")
            check.setCheckable(True)
            check.setChecked(bool(t.get("done")))
            check.setCursor(Qt.CursorShape.PointingHandCursor)
            check.clicked.connect(lambda checked=False, tid=t["id"]: self.toggle_todo(tid))
            lbl = QLabel(t.get("text", ""))
            lbl.setWordWrap(True)
            lbl.setFont(font(12, t.get("done", False), strike=t.get("done", False)))
            if t.get("done"):
                lbl.setStyleSheet(f"color: {self.pal['muted']};")
            lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            del_b = QPushButton("✕")
            del_b.setObjectName("iconBtn")
            del_b.setToolTip("삭제")
            del_b.setCursor(Qt.CursorShape.PointingHandCursor)
            del_b.clicked.connect(lambda checked=False, tid=t["id"]: self.delete_todo(tid))
            h.addWidget(check)
            h.addWidget(lbl, 1)
            h.addWidget(del_b)
            self.todo_list_layout.addWidget(frame)

    def add_todo(self):
        text = self.todo_input.text().strip()
        if not text:
            self.todo_input.setFocus()
            return
        self.store.today_todos().append({"id": uid(), "text": text[:60], "done": False})
        self.todo_input.clear()
        self.store.save()
        self.render_todos()
        self.fit_height()

    def toggle_todo(self, tid):
        for t in self.store.today_todos():
            if t.get("id") == tid:
                t["done"] = not t.get("done")
        self.store.save()
        self.render_todos()
        self.render_speech()

    def delete_todo(self, tid):
        key = _dt.date.today().isoformat()
        self.store.data["todos"][key] = [t for t in self.store.today_todos() if t.get("id") != tid]
        self.store.save()
        self.render_todos()
        self.fit_height()

    # ══════════════ 타이머 ══════════════
    def timer_minutes(self) -> int:
        return int(self.timer["customMin"]) if self.timer["mode"] == "custom" else int(self.timer["mode"])

    def timer_total_seconds(self) -> int:
        return self.timer_minutes() * 60

    def init_timer(self):
        self.timer["total"] = self.timer_total_seconds()
        self.timer["remaining"] = self.timer["total"]
        self.timer["running"] = False
        self.timer["endAt"] = 0.0

    def reset_timer(self):
        self.init_timer()
        self.render_timer()

    def toggle_timer(self):
        if self.timer["running"]:
            self.timer["remaining"] = max(0, int(math.ceil(self.timer["endAt"] - time.time())))
            self.timer["running"] = False
            self.timer["endAt"] = 0.0
        else:
            if self.timer["remaining"] <= 0:
                self.timer["remaining"] = self.timer["total"]
            self.timer["running"] = True
            self.timer["endAt"] = time.time() + self.timer["remaining"]
        self.render_timer()

    def tick_timer(self):
        if not self.timer["running"]:
            return
        rem = max(0, int(math.ceil(self.timer["endAt"] - time.time())))
        if rem != self.timer["remaining"]:
            self.timer["remaining"] = rem
            if rem <= 0:
                self.finish_timer()
                return
            self.render_timer()

    def finish_timer(self):
        was_custom = self.timer["mode"] == "custom"
        was_mode = self.timer["mode"]
        mins = self.timer_minutes()
        self.timer["running"] = False
        self.timer["endAt"] = 0.0
        self.timer["total"] = self.timer_total_seconds()
        self.timer["remaining"] = self.timer["total"]
        self.render_timer()
        if (not was_custom) and int(was_mode) == 5:
            msg = "휴식 끝! 다시 집중해 볼까요?"
        else:
            msg = f"{mins}분 집중 완료! 잠깐 쉬어 가요 🌿"
        self.toast_requested.emit("⏱ 집중 타이머 완료", msg)
        self.flash_speech(f"우와, {mins}분 집중 완료! 정말 잘했어요 ✨", 7000)

    def set_timer_mode(self, mode):
        self.timer["mode"] = mode
        self.store.data.setdefault("timerPrefs", {})["mode"] = mode
        self.store.save()
        self.reset_timer()

    def on_custom_min(self, value: int):
        self.timer["customMin"] = int(value)
        self.store.data.setdefault("timerPrefs", {})["customMin"] = int(value)
        if self.timer["mode"] == "custom" and not self.timer["running"]:
            self.timer["total"] = self.timer_total_seconds()
            self.timer["remaining"] = self.timer["total"]
        self.store.save()
        self.render_timer()

    def render_timer(self):
        t = self.timer
        total = max(1, t["total"])
        mins = self.timer_minutes()
        caption = "직접 설정" if t["mode"] == "custom" else ("휴식 시간" if int(t["mode"]) == 5 else "집중 시간")
        self.ring.set_state(t["remaining"], total, caption)
        for mode, b in self.timer_btns.items():
            with QSignalBlocker(b):
                b.setChecked(mode == t["mode"])
        self.custom_row.setVisible(t["mode"] == "custom")
        with QSignalBlocker(self.custom_spin):
            self.custom_spin.setValue(int(self.timer["customMin"]))
        if t["running"]:
            self.timer_toggle.setText("일시정지")
            self.timer_toggle.setObjectName("btnPause")
        else:
            self.timer_toggle.setText("계속" if t["remaining"] < t["total"] else "시작")
            self.timer_toggle.setObjectName("btnPrimary")
        repolish(self.timer_toggle)
        self.sec["timer"]["badge"].setText(f"⏳ {mins}분" if t["running"] else f"{mins}분")

    # ══════════════ 알림 말풍선 ══════════════
    def render_alarms(self):
        clear_layout(self.alarm_list_layout)
        reminders = sorted(self.store.data.get("reminders", []), key=lambda r: r.get("at", 0))
        pending = sum(1 for r in reminders if not r.get("fired"))
        self.sec["alarm"]["badge"].setText(str(pending))
        if not reminders:
            empty = QLabel("예약된 알림이 없어요. +5분을 눌러 말풍선을 받아 보세요!")
            empty.setObjectName("empty")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.alarm_list_layout.addWidget(empty)
            return
        for r in reminders:
            frame = QFrame()
            frame.setObjectName("item")
            h = QHBoxLayout(frame)
            h.setContentsMargins(8, 6, 6, 6)
            h.setSpacing(7)
            state = QLabel("울림" if r.get("fired") else "대기")
            state.setObjectName("alarmStateFired" if r.get("fired") else "alarmState")
            h.addWidget(state)
            col = QVBoxLayout()
            col.setSpacing(0)
            title = QLabel(r.get("text", ""))
            title.setObjectName("itemTitle")
            title.setWordWrap(True)
            sub = QLabel(core.fmt_when_ts(int(r.get("at", 0))))
            sub.setObjectName("itemSub")
            col.addWidget(title)
            col.addWidget(sub)
            h.addLayout(col, 1)
            del_b = QPushButton("✕")
            del_b.setObjectName("iconBtn")
            del_b.setToolTip("삭제")
            del_b.setCursor(Qt.CursorShape.PointingHandCursor)
            del_b.clicked.connect(lambda checked=False, rid=r["id"]: self.delete_alarm(rid))
            h.addWidget(del_b)
            if r.get("fired"):
                frame.setGraphicsEffect(None)
                frame.setStyleSheet("QFrame#item { background: transparent; }")
            self.alarm_list_layout.addWidget(frame)

    def add_reminder(self, text: str, at_ms: int):
        self.store.data.setdefault("reminders", []).append(
            {"id": uid(), "text": text[:60], "at": int(at_ms), "fired": False})
        self.store.save()
        self.render_alarms()
        self.fit_height()
        self.reposition_requested.emit()

    def add_alarm_from_form(self):
        text = self.alarm_text.text().strip()
        if not text:
            self.alarm_text.setFocus()
            return
        qdt = self.alarm_dt.dateTime()
        d = _dt.datetime(qdt.date().year(), qdt.date().month(), qdt.date().day(), qdt.time().hour(), qdt.time().minute())
        ts = int(d.timestamp() * 1000)
        if ts <= int(time.time() * 1000) + 500:
            self.toast_requested.emit("🔔 알림 말풍선", "지금보다 조금 뒤 시각을 골라 주세요.")
            return
        self.add_reminder(text, ts)
        self.alarm_text.clear()
        self.toast_requested.emit("🔔 알림 예약 완료", f"{core.fmt_when_ts(ts)}에 말풍선으로 알려드릴게요!")

    def add_quick_alarm(self, mins: int):
        text = self.alarm_text.text().strip() or ("잠깐 쉬어 가는 시간이에요" if mins >= 25 else "알림 말풍선이 도착했어요!")
        ts = int(time.time() * 1000) + mins * 60 * 1000
        self.add_reminder(text, ts)
        self.alarm_text.clear()
        self.toast_requested.emit("🔔 알림 예약 완료", f"{mins}분 뒤({core.fmt_when_ts(ts)}) 알려드릴게요!")

    def preview_toast(self):
        text = self.alarm_text.text().strip() or self.pal.get("greeting") or "이렇게 말풍선이 떠요!"
        self.toast_requested.emit("🔔 알림 말풍선", text)

    def delete_alarm(self, rid):
        self.store.data["reminders"] = [r for r in self.store.data.get("reminders", []) if r.get("id") != rid]
        self.store.save()
        self.render_alarms()
        self.fit_height()

    def check_alarms(self):
        now_ms = int(time.time() * 1000)
        due = [r for r in self.store.data.get("reminders", []) if not r.get("fired") and int(r.get("at", 0)) <= now_ms]
        if not due:
            return
        for r in due:
            r["fired"] = True
        self.store.save()
        self.render_alarms()
        for i, r in enumerate(due[:3]):
            if i == 0:
                self.toast_requested.emit("🔔 알림 말풍선", r.get("text", ""))
            else:
                QTimer.singleShot(350 * i, lambda text=r.get("text", ""): self.toast_requested.emit("🔔 알림 말풍선", text))
        self.flash_speech(f"알림이 도착했어요: {due[0].get('text', '')}", 6000)

    def tick_second(self):
        self.check_alarms()
        today = _dt.date.today()
        if today != self.today:
            self.today = today
            self.store.ensure_today()
            self.refresh_all()
            self.changed.emit()

    # ══════════════ 스킨 ══════════════
    def on_skin_clicked(self, cid: str):
        self.store.data["skin"] = cid
        self.store.save()
        self.apply_theme()
        self.sync_skin_ui()
        self.changed.emit()
        self.render_speech()

    def set_dark(self, checked: bool):
        self.store.data["dark"] = bool(checked)
        self.store.save()
        self.apply_theme()
        self.changed.emit()

    def pick_color(self, which: str):
        custom = self.store.data.setdefault("custom", {})
        cur = custom.get("bg" if which == "bg" else "accent", "#FFF1C9")
        title = "배경색 고르기" if which == "bg" else "포인트색 고르기"
        color = QColorDialog.getColor(QColor(cur), self, title)
        if not color.isValid():
            return
        custom["bg" if which == "bg" else "accent"] = color.name()
        self.store.data["skin"] = "custom"
        self.store.save()
        self.apply_theme()
        self.sync_skin_ui()
        self.changed.emit()
        self.render_speech()

    def choose_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "내 스킨 이미지 고르기", "", "이미지 파일 (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:
            return
        pm = QPixmap(path)
        if pm.isNull():
            self.toast_requested.emit("🎨 내 스킨", "이미지를 열지 못했어요. 다른 파일로 시도해 주세요.")
            return
        if pm.width() > 720 or pm.height() > 720:
            pm = pm.scaled(720, 720, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        target = self.store.custom_image_file()
        if pm.save(target, "PNG"):
            custom = self.store.data.setdefault("custom", {})
            custom["image"] = target
            self.store.data["skin"] = "custom"
            self.store.save()
            self.apply_theme()
            self.sync_skin_ui()
            self.changed.emit()
            self.render_speech()
            self.toast_requested.emit("🎨 내 스킨 적용 완료", "올린 사진이 캐릭터 자리와 포인트에 적용됐어요!")
        else:
            self.toast_requested.emit("🎨 내 스킨", "이미지를 저장하지 못했어요.")

    def clear_image(self):
        custom = self.store.data.setdefault("custom", {})
        img = custom.get("image")
        if img and os.path.isfile(img):
            try:
                os.remove(img)
            except OSError:
                pass
        custom["image"] = None
        self.store.save()
        self.apply_theme()
        self.sync_skin_ui()
        self.changed.emit()
        self.render_speech()
        self.toast_requested.emit("🎨 내 스킨", "올린 이미지를 뺐어요.")

    # ══════════════ 전체 갱신 ══════════════
    def refresh_all(self):
        self.today = _dt.date.today()
        self.pal = palette(self.store.data["skin"], self.store.data["custom"], self.store.data["dark"])
        self.render_calendar()
        self.render_ddays()
        self.render_todos()
        self.render_alarms()
        self.render_timer()
        self.apply_sections()
        self.update_avatars()
        self.sync_skin_ui()
        self.render_speech()

    def showEvent(self, e):
        super().showEvent(e)
        self.refresh_all()
        self.fit_height()


def uid() -> str:
    import random
    return f"{int(time.time() * 1000):x}{random.randrange(1 << 20):05x}"


def short_escape(s: str) -> str:
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
