"""전두 유니버스 윈도우 달력 — 달력 계산 순수 파이썬 모듈 (Qt 의존 없음)."""
from __future__ import annotations

import datetime as _dt
import os
import sys

from jeondu_data import CHARACTERS, HOLIDAYS, LUNAR_MONTHS, RANGE_MAX, RANGE_MIN

DOW_SUN = ["일", "월", "화", "수", "목", "금", "토"]
DOW_MON = ["월", "화", "수", "목", "금", "토", "일"]


def app_base_dir() -> str:
    """PyInstaller onefile(__MEIPASS)과 소스 실행 모두에서 리소스 기준 폴더."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(*parts: str) -> str:
    return os.path.join(app_base_dir(), *parts)


def data_dir() -> str:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    path = os.path.join(base, "JeonduWindowCalendar")
    os.makedirs(path, exist_ok=True)
    return path


# ── 날짜 기본 ─────────────────────────────────────────
def parse_iso(s: str) -> _dt.date:
    y, m, d = s.split("-")
    return _dt.date(int(y), int(m), int(d))


def iso(d: _dt.date) -> str:
    return d.isoformat()


def dow_sun(d: _dt.date) -> int:
    """일요일=0 ... 토요일=6"""
    return (d.weekday() + 1) % 7


def fmt_date_ko(d: _dt.date) -> str:
    return f"{d.year}년 {d.month}월 {d.day}일 ({DOW_SUN[dow_sun(d)]})"


def fmt_when_ts(ts: int) -> str:
    d = _dt.datetime.fromtimestamp(ts / 1000)
    today = _dt.date.today()
    ds = d.date()
    if ds == today:
        day = "오늘"
    elif ds == today + _dt.timedelta(days=1):
        day = "내일"
    else:
        day = f"{d.month}월 {d.day}일"
    h = d.hour
    ampm = "오전" if h < 12 else "오후"
    h12 = h % 12 or 12
    return f"{day} {ampm} {h12}:{d.minute:02d}"


def ampm_time(d: _dt.datetime) -> str:
    h = d.hour
    ampm = "오전" if h < 12 else "오후"
    return f"{ampm} {h % 12 or 12}:{d.minute:02d}"


# ── 음력 ──────────────────────────────────────────────
def lunar_for(d: _dt.date):
    """(month, day, is_leap) 또는 None."""
    key = d.year * 10000 + d.month * 100 + d.day
    if not LUNAR_MONTHS or key < LUNAR_MONTHS[0][0]:
        return None
    cur = None
    for entry in LUNAR_MONTHS:
        if entry[0] <= key:
            cur = entry
        else:
            break
    if cur is None:
        return None
    sy, sm, sd = cur[0] // 10000, (cur[0] // 100) % 100, cur[0] % 100
    day = (d - _dt.date(sy, sm, sd)).days + 1
    if day < 1 or day > 30:
        return None
    return (cur[1], day, bool(cur[2]))


def lunar_short(info) -> str:
    if not info:
        return ""
    month, day, leap = info
    if day == 1:
        return f"{'윤' if leap else ''}{month}월"
    return str(day)


def lunar_full(info) -> str:
    if not info:
        return ""
    month, day, leap = info
    return f"음력 {'윤' if leap else ''}{month}월 {day}일"


# ── 공휴일 / D-day ─────────────────────────────────────
def holiday_for(d: _dt.date):
    return HOLIDAYS.get(d.isoformat())


def diff_days(target: _dt.date, base: _dt.date) -> int:
    return (target - base).days


def dday_label(target: _dt.date, base: _dt.date | None = None) -> str:
    diff = diff_days(target, base or _dt.date.today())
    if diff > 0:
        return f"D-{diff}"
    if diff == 0:
        return "D-DAY"
    return f"D+{-diff}"


def sorted_ddays(ddays: list, today: _dt.date) -> list:
    """dict 목록에 diff, label 을 붙여 정렬: 다가오는 것(가까운 순) → 지난 것(가까운 순)."""
    out = []
    for item in ddays:
        try:
            target = parse_iso(item["date"])
        except Exception:
            continue
        diff = diff_days(target, today)
        row = dict(item)
        row["diff"] = diff
        row["label"] = dday_label(target, today)
        row["target"] = target
        out.append(row)
    out.sort(key=lambda r: (1 if r["diff"] < 0 else 0, abs(r["diff"])))
    return out


def next_holiday_info(from_date: _dt.date, within: int = 10):
    for key in sorted(HOLIDAYS.keys()):
        d = parse_iso(key)
        if d <= from_date:
            continue
        diff = (d - from_date).days
        if diff > within:
            break
        h = HOLIDAYS[key]
        if h.get("kind") in ("substitute", "election"):
            continue
        return d, diff, h["name"]
    return None


def month_range():
    return (RANGE_MIN[0] * 12 + RANGE_MIN[1] - 1, RANGE_MAX[0] * 12 + RANGE_MAX[1] - 1)


def month_index(y: int, m: int) -> int:
    return y * 12 + (m - 1)


def in_range(d: _dt.date) -> bool:
    return _dt.date(RANGE_MIN[0], RANGE_MIN[1], 1) <= d <= _dt.date(RANGE_MAX[0], RANGE_MAX[1], 31)


def character_by_id(cid: str):
    for c in CHARACTERS:
        if c["id"] == cid:
            return c
    return CHARACTERS[0]


def remaining_day_count(info) -> int:
    """음력 월의 대소(그 달이 29일인지 30일인지) 추정용 — 달력에서 1일만 표시하므로 미사용."""
    return 30
