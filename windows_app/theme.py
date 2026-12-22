"""테마 색 계산 — 웹 미리보기(app.js)와 같은 규칙."""
from __future__ import annotations

from jeondu_data import CHARACTERS

CUSTOM_DEFAULT = {"bg": "#FFF1C9", "accent": "#F5B841", "image": None}


def hex_to_rgb(hex_color: str):
    h = str(hex_color or "").lstrip("#")
    if len(h) == 3:
        h = "".join(c + c for c in h)
    try:
        n = int(h, 16)
    except ValueError:
        return (245, 184, 65)
    return ((n >> 16) & 255, (n >> 8) & 255, n & 255)


def rgb_to_hex(r, g, b) -> str:
    return "#" + "".join(f"{max(0, min(255, round(v))):02x}" for v in (r, g, b))


def mix(a: str, b: str, t: float) -> str:
    A, B = hex_to_rgb(a), hex_to_rgb(b)
    return rgb_to_hex(A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t, A[2] + (B[2] - A[2]) * t)


def rgba(hex_color: str, alpha: float) -> str:
    r, g, b = hex_to_rgb(hex_color)
    return f"rgba({r},{g},{b},{alpha:.3f})"


def is_light_color(hex_color: str) -> bool:
    r, g, b = hex_to_rgb(hex_color)
    return (0.299 * r + 0.587 * g + 0.114 * b) > 158


def current_character(skin_id: str):
    if skin_id == "custom":
        return None
    for c in CHARACTERS:
        if c["id"] == skin_id:
            return c
    return CHARACTERS[0]


def palette(skin_id: str, custom: dict, dark: bool) -> dict:
    """QSS·QPainter 에서 쓰는 색 사전."""
    custom = custom or CUSTOM_DEFAULT
    if skin_id == "custom":
        acc = custom.get("accent") or "#F5B841"
        bg = custom.get("bg") or "#FFF1C9"
        pal = {
            "id": "custom", "name": "내 스킨", "color": acc, "deep": mix(acc, "#000000", 0.56),
            "soft": mix(acc, "#ffffff", 0.86), "soft2": mix(acc, "#ffffff", 0.70),
            "grad1": mix(bg, "#ffffff", 0.12), "grad2": mix(bg, acc, 0.38),
            "greeting": "오늘도 나답게, 화이팅!",
        }
    else:
        pal = current_character(skin_id)
    accent = pal["color"]
    light = is_light_color(accent)
    p = {
        "skin_id": skin_id,
        "name": pal["name"],
        "dark": dark,
        "accent": accent,
        "accent_strong": mix(accent, "#ffffff", 0.12) if dark else mix(accent, "#000000", 0.20),
        "accent_deep": mix(accent, "#ffffff", 0.58) if dark else pal["deep"],
        "tint": mix(accent, "#1c1c28", 0.80) if dark else pal["soft"],
        "tint2": mix(accent, "#1c1c28", 0.66) if dark else pal["soft2"],
        "on_accent": ("#1d1502" if dark else pal["deep"]) if light else "#ffffff",
        "greeting": pal.get("greeting", "오늘도 화이팅!"),
        "is_light_accent": light,
    }
    # 표면 색
    if dark:
        p.update({
            "text": "#f4f2f8", "muted": "#a6a0b3", "panel": "#1e1e2a", "panel_alpha": 247,
            "panel_solid": "#242432", "panel2": "#2a2a3a", "line": "#34ffffff", "line_strong": "#4dffffff",
            "hover": "#14ffffff", "red": "#ff6b6f", "blue": "#79adff", "green": "#69db7c", "orange": "#ffa94d",
            "hover_fill": "#141c1c28", "item_bg": "#242432",
        })
    else:
        p.update({
            "text": "#2a2430", "muted": "#7d7686", "panel": "#ffffff", "panel_alpha": 246,
            "panel_solid": "#ffffff", "panel2": "#f7f5f9", "line": "#1828143c", "line_strong": "#2b28143c",
            "hover": "#0f28143c", "red": "#e5484d", "blue": "#2f6fed", "green": "#2f9e44", "orange": "#e8590c",
            "hover_fill": "#0f28143c",
        })
    return p


def app_qss(p: dict) -> str:
    return f"""
    QWidget {{ color: {p['text']}; font-family: 'Malgun Gothic', 'Noto Sans CJK KR', 'Apple SD Gothic Neo', sans-serif; }}
    QToolTip {{ background: {p['panel_solid']}; color: {p['text']}; border: 1px solid {p['line_strong']}; padding: 4px 8px; }}
    QScrollArea {{ background: transparent; border: none; }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QWidget#popupContent, QWidget#sectionBody {{ background: transparent; }}
    QScrollBar:vertical {{ width: 9px; background: transparent; margin: 2px 0 2px 0; }}
    QScrollBar::handle:vertical {{ background: {p['line_strong']}; border-radius: 4px; min-height: 26px; }}
    QScrollBar::handle:vertical:hover {{ background: {p['muted']}; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}

    QLineEdit, QDateEdit, QDateTimeEdit, QSpinBox {{
        background: {p['panel_solid']}; color: {p['text']}; border: 1px solid {p['line_strong']};
        border-radius: 9px; padding: 5px 8px; font-size: 9pt; min-height: 20px;
        selection-background-color: {p['accent']}; selection-color: {p['on_accent']};
    }}
    QLineEdit:focus, QDateEdit:focus, QDateTimeEdit:focus, QSpinBox:focus {{ border: 1px solid {p['accent_strong']}; }}
    QDateEdit::drop-down, QDateTimeEdit::drop-down {{ border: none; width: 20px; }}
    QSpinBox::up-button, QSpinBox::down-button {{ width: 14px; border: none; background: transparent; }}

    QPushButton#btnAdd {{ background: {p['accent']}; color: {p['on_accent']}; border: none; border-radius: 9px;
        font-size: 9pt; font-weight: 700; padding: 6px 12px; min-height: 20px; }}
    QPushButton#btnAdd:hover {{ background: {p['accent_strong']}; }}
    QPushButton#btnSmall {{ background: {p['panel_solid']}; color: {p['text']}; border: 1px solid {p['line_strong']};
        border-radius: 10px; font-size: 9pt; font-weight: 600; padding: 6px 12px; min-height: 18px; }}
    QPushButton#btnSmall:hover {{ background: {p['hover']}; }}
    QPushButton#btnPrimary {{ background: {p['accent']}; color: {p['on_accent']}; border: none; border-radius: 10px;
        font-size: 9pt; font-weight: 700; padding: 6px 12px; min-height: 18px; }}
    QPushButton#btnPrimary:hover {{ background: {p['accent_strong']}; }}
    QPushButton#btnPause {{ background: {p['tint2']}; color: {p['accent_deep']}; border: 1px solid {p['line_strong']};
        border-radius: 10px; font-size: 9pt; font-weight: 700; padding: 6px 12px; min-height: 18px; }}
    QPushButton#chip {{ background: {p['panel_solid']}; color: {p['text']}; border: 1px solid {p['line_strong']};
        border-radius: 13px; padding: 4px 10px; font-size: 8.5pt; font-weight: 600; }}
    QPushButton#chip:hover {{ background: {p['hover']}; }}
    QPushButton#chip:checked {{ background: {p['accent']}; color: {p['on_accent']}; border-color: transparent; }}
    QPushButton#iconBtn {{ background: transparent; color: {p['muted']}; border: none; border-radius: 8px;
        font-size: 10.5pt; padding: 2px; min-width: 26px; min-height: 26px; }}
    QPushButton#iconBtn:hover {{ background: {p['hover']}; color: {p['text']}; }}
    QPushButton#iconBtnDanger:hover {{ background: rgba(229,72,77,0.12); color: {p['red']}; }}
    QPushButton#navBtn {{ background: transparent; color: {p['muted']}; border: none; border-radius: 9px;
        font-size: 13pt; font-weight: 700; min-width: 28px; min-height: 28px; }}
    QPushButton#navBtn:hover {{ background: {p['hover']}; color: {p['text']}; }}
    QPushButton#navBtn:disabled {{ color: {p['line_strong']}; }}
    QPushButton#pillBtn {{ background: {p['tint']}; color: {p['accent_deep']}; border: 1px solid {p['line']};
        border-radius: 13px; padding: 4px 11px; font-size: 9pt; font-weight: 700; }}
    QPushButton#pillBtn:hover {{ background: {p['tint2']}; }}

    QPushButton#accHead {{ background: transparent; border: none; border-radius: 12px; padding: 7px 8px; }}
    QPushButton#accHead:hover {{ background: {p['hover']}; }}
    QFrame#acc {{ background: {p['panel2']}; border: 1px solid {p['line']}; border-radius: 13px; }}
    QLabel#accTitle {{ font-size: 9.5pt; font-weight: 700; }}
    QLabel#accBadge {{ background: {p['tint']}; color: {p['accent_deep']}; border-radius: 9px;
        font-size: 8pt; font-weight: 700; padding: 2px 7px; }}
    QLabel#accBadgeAccent {{ background: {p['accent']}; color: {p['on_accent']}; border-radius: 9px;
        font-size: 8pt; font-weight: 700; padding: 2px 7px; }}
    QLabel#accChev {{ color: {p['muted']}; font-size: 8pt; }}
    QFrame#item {{ background: {p['panel_solid']}; border: 1px solid {p['line']}; border-radius: 11px; }}
    QLabel#itemTitle {{ font-size: 9pt; font-weight: 700; }}
    QLabel#itemSub {{ color: {p['muted']}; font-size: 7.8pt; }}
    QLabel#muted {{ color: {p['muted']}; font-size: 8pt; }}
    QLabel#empty {{ color: {p['muted']}; font-size: 8.5pt; border: 1px dashed {p['line_strong']};
        border-radius: 10px; padding: 10px; }}
    QLabel#ddBadge {{ background: {p['tint']}; color: {p['accent_deep']}; border-radius: 8px;
        font-size: 8pt; font-weight: 700; padding: 3px 4px; }}
    QLabel#ddBadgeToday {{ background: {p['accent']}; color: {p['on_accent']}; border-radius: 8px;
        font-size: 8pt; font-weight: 700; padding: 3px 4px; }}
    QLabel#ddBadgePast {{ background: transparent; color: {p['muted']}; border: 1px solid {p['line']};
        border-radius: 8px; font-size: 8pt; font-weight: 600; padding: 3px 4px; }}
    QLabel#nearestTag {{ background: {p['accent']}; color: {p['on_accent']}; border-radius: 9px;
        font-size: 7.5pt; font-weight: 700; padding: 2px 6px; }}
    QLabel#alarmState {{ background: {p['tint']}; color: {p['accent_deep']}; border-radius: 9px;
        font-size: 7.5pt; font-weight: 700; padding: 2px 6px; }}
    QLabel#alarmStateFired {{ background: transparent; color: {p['muted']}; border: 1px solid {p['line']};
        border-radius: 9px; font-size: 7.5pt; font-weight: 600; padding: 2px 6px; }}

    QProgressBar#todoBar {{ background: {p['line']}; border: none; border-radius: 2px; max-height: 5px; min-height: 5px; }}
    QProgressBar#todoBar::chunk {{ background: {p['accent_strong']}; border-radius: 2px; }}
    QPushButton#todoCheck {{ background: {p['panel_solid']}; border: 1.5px solid {p['line_strong']}; border-radius: 7px;
        min-width: 20px; max-width: 20px; min-height: 20px; max-height: 20px; color: transparent; font-weight: 900; font-size: 9pt; }}
    QPushButton#todoCheck:checked {{ background: {p['accent']}; border-color: {p['accent']}; color: {p['on_accent']}; }}
    QPushButton#skinCard, QToolButton#skinCard {{ background: {p['panel_solid']}; color: {p['text']}; border: 1.5px solid {p['line']};
        border-radius: 12px; font-size: 8.5pt; font-weight: 700; padding: 4px 2px 5px 2px; }}
    QPushButton#skinCard:hover, QToolButton#skinCard:hover {{ border-color: {p['accent_strong']}; }}
    QPushButton#skinCard:checked, QToolButton#skinCard:checked {{ border-color: {p['accent_strong']}; background: {p['tint']}; color: {p['accent_deep']}; }}
    QFrame#customBox {{ background: {p['panel_solid']}; border: 1px solid {p['line']}; border-radius: 12px; }}
    QPushButton#colorSwatch {{ border: 1px solid {p['line_strong']}; border-radius: 8px; }}
    QCheckBox#darkCheck {{ font-size: 8.5pt; color: {p['muted']}; spacing: 6px; }}
    QCheckBox#darkCheck::indicator {{ width: 30px; height: 16px; border-radius: 8px; background: {p['line_strong']}; }}
    QCheckBox#darkCheck::indicator:checked {{ background: {p['accent_strong']}; }}
    QCalendarWidget QWidget {{ color: {p['text']}; background: {p['panel_solid']}; }}
    QCalendarWidget QAbstractItemView:enabled {{ color: {p['text']}; background: {p['panel_solid']};
        selection-background-color: {p['accent']}; selection-color: {p['on_accent']}; }}
    QCalendarWidget QToolButton {{ color: {p['text']}; background: transparent; font-weight: 700; }}
    QMenu {{ background: {p['panel_solid']}; color: {p['text']}; border: 1px solid {p['line_strong']}; padding: 4px; }}
    QMenu::item {{ padding: 6px 20px 6px 12px; border-radius: 6px; }}
    QMenu::item:selected {{ background: {p['tint']}; color: {p['accent_deep']}; }}
    QMenu::separator {{ height: 1px; background: {p['line']}; margin: 4px 8px; }}
    """
