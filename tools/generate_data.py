#!/usr/bin/env python3
"""전두 유니버스 윈도우 달력 — 달력 데이터 생성기.

같은 데이터를 웹앱(calendar-data.js)과 윈도우 앱(jeondu_data.py)에 함께 씁니다.
- 음력 월 시작일: 한국천문연구원 달력자료(2026~2028)와 korean-lunar-calendar 로 생성
- 공휴일/대체공휴일: 한국천문연구원 달력자료 + 관공서의 공휴일에 관한 규정(2026-05-01 개정 반영)

실행: python3 tools/generate_data.py
필요: pip install korean-lunar-calendar
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys

from korean_lunar_calendar import KoreanLunarCalendar

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RANGE_MIN = (2026, 1)
RANGE_MAX = (2028, 12)

# ── 캐릭터 (공식 설정: downloads/전두유니버스_캐릭터_기본사항.md, 2026-12-21 기준) ──
CHARACTERS = [
    {
        "id": "jeondu", "name": "전두", "brain": "전두엽", "prop": "전구", "mbti": "ENTP",
        "slogan": "아이디어부터 펼쳐요", "greeting": "좋은 생각이 떠오르는 날!",
        "color": "#F5B841", "deep": "#6B4300", "soft": "#FFF4D6", "soft2": "#FFE7AE",
        "light": "#FFF9EA", "grad1": "#FFF4CE", "grad2": "#FFDF95",
    },
    {
        "id": "pyeoni", "name": "편이", "brain": "편도체", "prop": "리본", "mbti": "ISFJ",
        "slogan": "계획표를 차근차근", "greeting": "하나씩 차근차근 해 보자!",
        "color": "#F58FB4", "deep": "#8A2B50", "soft": "#FFE9F1", "soft2": "#FFD2E2",
        "light": "#FFF5F9", "grad1": "#FFE6F0", "grad2": "#FFC3D9",
    },
    {
        "id": "haemi", "name": "해미", "brain": "해마", "prop": "물음표", "mbti": "INTP",
        "slogan": "왜?를 끝까지 파고들어요", "greeting": "궁금한 건 끝까지 파고들어 봐!",
        "color": "#6EA8E8", "deep": "#1F4E8C", "soft": "#E8F2FF", "soft2": "#CBE2FF",
        "light": "#F3F8FF", "grad1": "#DFEDFF", "grad2": "#B9D8FF",
    },
    {
        "id": "gangi", "name": "강이", "brain": "전대상피질", "prop": "불꽃", "mbti": "ESTJ",
        "slogan": "목표를 정하고 바로 시작!", "greeting": "목표 정하고 바로 시작!",
        "color": "#E8544E", "deep": "#8C1F1B", "soft": "#FFEAE7", "soft2": "#FFC9C4",
        "light": "#FFF4F3", "grad1": "#FFE2DF", "grad2": "#FFBDB7",
    },
    {
        "id": "somi", "name": "소미", "brain": "소뇌", "prop": "아령", "mbti": "ESTP",
        "slogan": "직접 해보며 익혀요", "greeting": "직접 해 보며 신나게!",
        "color": "#F59042", "deep": "#8A4400", "soft": "#FFF1E3", "soft2": "#FFD9B5",
        "light": "#FFF8F1", "grad1": "#FFEAD3", "grad2": "#FFD09E",
    },
    {
        "id": "sion", "name": "시온", "brain": "시상", "prop": "더듬이", "mbti": "ENFP",
        "slogan": "친구와 이야기하며 배워요", "greeting": "오늘 하루도 신호 수신 완료!",
        "color": "#B58BE8", "deep": "#5A2C8C", "soft": "#F2E9FF", "soft2": "#E0CFFF",
        "light": "#F9F5FF", "grad1": "#EFE4FF", "grad2": "#D5BEFF",
    },
    {
        "id": "gani", "name": "간이", "brain": "시상하부", "prop": "새싹", "mbti": "ISFP",
        "slogan": "내 속도로 조용히 집중해요", "greeting": "내 속도로 조용히, 쉬어 가자.",
        "color": "#9BCB6A", "deep": "#3D6B14", "soft": "#EFF9E3", "soft2": "#D9F0BE",
        "light": "#F7FCF1", "grad1": "#EAF8DA", "grad2": "#C8E8A4",
    },
]


def holiday(name, short, kind="holiday", note="", for_=""):
    d = {"name": name, "short": short, "kind": kind, "note": note or name}
    if for_:
        d["for"] = for_
    return d


def build_holidays() -> dict:
    """2026~2028년 공휴일. KASI 달력자료와 2026년 공휴일법 개정(노동절·제헌절) 반영."""
    H = {}

    def add(date, name, short=None, kind="holiday", note="", for_=""):
        H[date] = holiday(name, short or name, kind, note, for_)

    # ── 2026 ──
    add("2026-01-01", "신정", note="1월 1일")
    add("2026-02-16", "설날 연휴", "설 연휴", note="설날 연휴 (음력 12월 30일)", for_="설날")
    add("2026-02-17", "설날", note="설날 (음력 1월 1일)")
    add("2026-02-18", "설날 연휴", "설 연휴", note="설날 연휴 (음력 1월 2일)", for_="설날")
    add("2026-03-01", "삼일절", note="삼일절")
    add("2026-03-02", "대체공휴일", "대체", kind="substitute", note="대체공휴일 (삼일절)", for_="삼일절")
    add("2026-05-01", "노동절", note="노동절 (2026년 공휴일 지정)")
    add("2026-05-05", "어린이날", note="어린이날")
    add("2026-05-24", "부처님오신날", "부처님", note="부처님오신날 (음력 4월 8일)")
    add("2026-05-25", "대체공휴일", "대체", kind="substitute", note="대체공휴일 (부처님오신날)", for_="부처님오신날")
    add("2026-06-03", "전국동시지방선거", "지방선거", kind="election", note="제9회 전국동시지방선거일")
    add("2026-06-06", "현충일", note="현충일")
    add("2026-07-17", "제헌절", note="제헌절 (2026년 공휴일 재지정)")
    add("2026-08-15", "광복절", note="광복절")
    add("2026-08-17", "대체공휴일", "대체", kind="substitute", note="대체공휴일 (광복절)", for_="광복절")
    add("2026-09-24", "추석 연휴", "추석 연휴", note="추석 연휴 (음력 8월 14일)", for_="추석")
    add("2026-09-25", "추석", note="추석 (음력 8월 15일)")
    add("2026-09-26", "추석 연휴", "추석 연휴", note="추석 연휴 (음력 8월 16일)", for_="추석")
    add("2026-10-03", "개천절", note="개천절")
    add("2026-10-05", "대체공휴일", "대체", kind="substitute", note="대체공휴일 (개천절)", for_="개천절")
    add("2026-10-09", "한글날", note="한글날")
    add("2026-12-25", "성탄절", note="기독탄신일 (성탄절)")

    # ── 2027 ──
    add("2027-01-01", "신정", note="1월 1일")
    add("2027-02-06", "설날 연휴", "설 연휴", note="설날 연휴 (음력 12월 30일)", for_="설날")
    add("2027-02-07", "설날", note="설날 (음력 1월 1일)")
    add("2027-02-08", "설날 연휴", "설 연휴", note="설날 연휴 (음력 1월 2일)", for_="설날")
    add("2027-02-09", "대체공휴일", "대체", kind="substitute", note="대체공휴일 (설날)", for_="설날")
    add("2027-03-01", "삼일절", note="삼일절")
    add("2027-05-01", "노동절", note="노동절")
    add("2027-05-03", "대체공휴일", "대체", kind="substitute", note="대체공휴일 (노동절)", for_="노동절")
    add("2027-05-05", "어린이날", note="어린이날")
    add("2027-05-13", "부처님오신날", "부처님", note="부처님오신날 (음력 4월 8일)")
    add("2027-06-06", "현충일", note="현충일")
    add("2027-07-17", "제헌절", note="제헌절")
    add("2027-07-19", "대체공휴일", "대체", kind="substitute", note="대체공휴일 (제헌절)", for_="제헌절")
    add("2027-08-15", "광복절", note="광복절")
    add("2027-08-16", "대체공휴일", "대체", kind="substitute", note="대체공휴일 (광복절)", for_="광복절")
    add("2027-09-14", "추석 연휴", "추석 연휴", note="추석 연휴 (음력 8월 14일)", for_="추석")
    add("2027-09-15", "추석", note="추석 (음력 8월 15일)")
    add("2027-09-16", "추석 연휴", "추석 연휴", note="추석 연휴 (음력 8월 16일)", for_="추석")
    add("2027-10-03", "개천절", note="개천절")
    add("2027-10-04", "대체공휴일", "대체", kind="substitute", note="대체공휴일 (개천절)", for_="개천절")
    add("2027-10-09", "한글날", note="한글날")
    add("2027-10-11", "대체공휴일", "대체", kind="substitute", note="대체공휴일 (한글날)", for_="한글날")
    add("2027-12-25", "성탄절", note="기독탄신일 (성탄절)")
    add("2027-12-27", "대체공휴일", "대체", kind="substitute", note="대체공휴일 (성탄절)", for_="성탄절")

    # ── 2028 ──
    add("2028-01-01", "신정", note="1월 1일")
    add("2028-01-26", "설날 연휴", "설 연휴", note="설날 연휴 (음력 12월 30일)", for_="설날")
    add("2028-01-27", "설날", note="설날 (음력 1월 1일)")
    add("2028-01-28", "설날 연휴", "설 연휴", note="설날 연휴 (음력 1월 2일)", for_="설날")
    add("2028-03-01", "삼일절", note="삼일절")
    add("2028-04-12", "국회의원선거일", "총선거", kind="election", note="제23대 국회의원선거일")
    add("2028-05-01", "노동절", note="노동절")
    add("2028-05-02", "부처님오신날", "부처님", note="부처님오신날 (음력 4월 8일)")
    add("2028-05-05", "어린이날", note="어린이날")
    add("2028-06-06", "현충일", note="현충일")
    add("2028-07-17", "제헌절", note="제헌절")
    add("2028-08-15", "광복절", note="광복절")
    add("2028-10-02", "추석 연휴", "추석 연휴", note="추석 연휴 (음력 8월 14일)", for_="추석")
    add("2028-10-03", "추석·개천절", "추석·개천절", note="추석 (음력 8월 15일) · 개천절", for_="추석")
    add("2028-10-04", "추석 연휴", "추석 연휴", note="추석 연휴 (음력 8월 16일)", for_="추석")
    add("2028-10-05", "대체공휴일", "대체", kind="substitute", note="대체공휴일 (추석·개천절)", for_="추석")
    add("2028-10-09", "한글날", note="한글날")
    add("2028-12-25", "성탄절", note="기독탄신일 (성탄절)")

    return dict(sorted(H.items()))


# 한국천문연구원 달력자료의 음력 월 시작일 (교차 검증용)
KASI_LUNAR_STARTS = {
    (2026, 1): "2026-02-17", (2026, 2): "2026-03-19", (2026, 3): "2026-04-17",
    (2026, 4): "2026-05-17", (2026, 5): "2026-06-15", (2026, 6): "2026-07-14",
    (2026, 7): "2026-08-13", (2026, 8): "2026-09-11", (2026, 9): "2026-10-11",
    (2026, 10): "2026-11-09", (2026, 11): "2026-12-09", (2026, 12): "2027-01-08",
    (2027, 1): "2027-02-07", (2027, 2): "2027-03-08", (2027, 3): "2027-04-07",
    (2027, 4): "2027-05-06", (2027, 5): "2027-06-05", (2027, 6): "2027-07-04",
    (2027, 7): "2027-08-02", (2027, 8): "2027-09-01", (2027, 9): "2027-09-30",
    (2027, 10): "2027-10-29", (2027, 11): "2027-11-28", (2027, 12): "2027-12-28",
    (2028, 1): "2028-01-27", (2028, 2): "2028-02-25", (2028, 3): "2028-03-26",
    (2028, 4): "2028-04-25", (2028, 5): "2028-05-24", (2028, 6): "2028-07-22",
    (2028, 7): "2028-08-20", (2028, 8): "2028-09-19", (2028, 9): "2028-10-18",
    (2028, 10): "2028-11-16", (2028, 11): "2028-12-16", (2028, 12): "2029-01-15",
}


def build_lunar_months() -> list:
    """음력 1일의 양력 날짜 목록: [[yyyymmdd, lunar_month, is_leap], ...]."""
    cal = KoreanLunarCalendar()
    start = dt.date(2025, 11, 1)
    end = dt.date(2029, 2, 15)
    last_key = None
    months = []
    d = start
    while d <= end:
        cal.setSolarDate(d.year, d.month, d.day)
        iso = cal.LunarIsoFormat().strip()  # "2026-01-01" 또는 윤달이면 "2028-05-01 Intercalation"
        is_leap = bool(cal.isIntercalation)
        ly, lm, ld = map(int, iso.split()[0].split("-"))
        key = (ly, lm, is_leap)
        if ld == 1 and key != last_key:
            months.append([d.year * 10000 + d.month * 100 + d.day, lm, 1 if is_leap else 0])
            last_key = key
        d += dt.timedelta(days=1)
    return months


def verify(months: list, holidays: dict):
    errors = []
    # KASI 표와 대조
    seen = {}
    for ymd, m, leap in months:
        d = dt.date(ymd // 10000, ymd // 100 % 100, ymd % 100)
        if not leap:
            ly = d.year - 1 if (m == 12 and d.month <= 2) else d.year
            if 2026 <= ly <= 2028:
                seen[(ly, m)] = d.isoformat()
    for key, want in KASI_LUNAR_STARTS.items():
        got = seen.get(key)
        if got != want:
            errors.append(f"lunar start mismatch {key}: got {got} want {want}")
    # 공휴일 요일 확인 (표기 검산)
    expected_weekday = {
        "2026-03-02": 0, "2026-05-25": 0, "2026-08-17": 0, "2026-10-05": 0,
        "2027-02-09": 1, "2027-05-03": 0, "2027-07-19": 0, "2027-08-16": 0,
        "2027-10-04": 0, "2027-10-11": 0, "2027-12-27": 0, "2028-10-05": 3,
    }
    for ds, wd in expected_weekday.items():
        d = dt.date.fromisoformat(ds)
        if d.weekday() != wd:
            errors.append(f"weekday mismatch {ds}: {d.weekday()} != {wd}")
    if errors:
        print("\n".join(errors))
        sys.exit(1)


def write_outputs(holidays: dict, months: list):
    chars = CHARACTERS
    # ── 웹앱용 JS ──
    js = "// 자동 생성 파일 (tools/generate_data.py) — 직접 고치지 말고 생성기를 다시 실행하세요.\n"
    js += "window.JEONDU_DATA = " + json.dumps({
        "range": {"min": list(RANGE_MIN), "max": list(RANGE_MAX)},
        "characters": chars,
        "holidays": holidays,
        "lunarMonths": months,
        "sources": {
            "lunar": "한국천문연구원 달력자료(2026~2028) · korean-lunar-calendar",
            "holidays": "한국천문연구원 달력자료 · 관공서의 공휴일에 관한 규정(2026-05-01 개정 반영: 노동절, 제헌절)",
        },
    }, ensure_ascii=False, separators=(",", ":")) + ";\n"
    with open(os.path.join(ROOT, "calendar-data.js"), "w", encoding="utf-8") as f:
        f.write(js)

    # ── 윈도우 앱용 PY ──
    py = '"""자동 생성 파일 (tools/generate_data.py) — 직접 고치지 말고 생성기를 다시 실행하세요."""\n'
    py += "RANGE_MIN = " + repr(RANGE_MIN) + "\n"
    py += "RANGE_MAX = " + repr(RANGE_MAX) + "\n"
    py += "CHARACTERS = " + repr(chars) + "\n"
    py += "HOLIDAYS = " + repr(holidays) + "\n"
    py += "LUNAR_MONTHS = " + repr(months) + "\n"
    with open(os.path.join(ROOT, "windows_app", "jeondu_data.py"), "w", encoding="utf-8") as f:
        f.write(py)

    print(f"wrote calendar-data.js, windows_app/jeondu_data.py "
          f"({len(holidays)} holidays, {len(months)} lunar months)")


if __name__ == "__main__":
    holidays = build_holidays()
    months = build_lunar_months()
    verify(months, holidays)
    write_outputs(holidays, months)
