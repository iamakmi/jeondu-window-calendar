"""로컬 JSON 저장소 · 자동 실행(레지스트리) · 리소스 경로."""
from __future__ import annotations

import datetime as _dt
import json
import os
import sys

from calendar_core import data_dir, resource_path
from theme import CUSTOM_DEFAULT

STORE_VERSION = 1
APP_NAME = "JeonduWindowCalendar"


def _today_iso() -> str:
    return _dt.date.today().isoformat()


def _uid() -> str:
    import time
    import random
    return f"{int(time.time() * 1000):x}{random.randrange(1 << 20):05x}"


def default_ddays() -> list:
    today = _dt.date.today()
    ty = today.year
    try:
        xmas = _dt.date(ty, 12, 25)
    except ValueError:
        xmas = _dt.date(ty, 12, 25)
    if xmas < today:
        xmas = _dt.date(ty + 1, 12, 25)
    out = [{"id": _uid(), "title": "크리스마스", "date": xmas.isoformat()}]
    new_year = _dt.date(ty + 1, 1, 1)
    if "2026-01-01" <= new_year.isoformat() <= "2028-12-31":
        out.append({"id": _uid(), "title": f"{ty + 1}년 새해", "date": new_year.isoformat()})
    return out


def default_todos() -> list:
    return [
        {"id": _uid(), "text": "캐릭터 스킨 구경하기", "done": False},
        {"id": _uid(), "text": "D-day 하나 추가해 보기", "done": False},
        {"id": _uid(), "text": "집중 타이머 25분 시작해 보기", "done": False},
    ]


def default_data() -> dict:
    return {
        "version": STORE_VERSION,
        "skin": "jeondu",
        "dark": False,
        "custom": dict(CUSTOM_DEFAULT),
        "collapsed": {"dday": False, "todo": False, "timer": True, "alarm": True, "skin": True},
        "ddays": None,  # 첫 실행 시 채움
        "todos": {},
        "reminders": [],
        "timerPrefs": {"mode": 25, "customMin": 15},
        "pos": None,
    }


class Store:
    def __init__(self, path: str | None = None):
        self.dir = data_dir()
        self.path = path or os.path.join(self.dir, "data.json")
        self.data = default_data()
        self.first_run = True
        self.load()

    def load(self):
        raw = None
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                raw = json.load(f)
        except (OSError, ValueError):
            raw = None
        self.first_run = raw is None
        d = default_data()
        if isinstance(raw, dict):
            for key in ("skin", "dark", "collapsed", "todos", "reminders", "timerPrefs", "pos"):
                if key in raw and raw[key] is not None:
                    d[key] = raw[key]
            if isinstance(raw.get("custom"), dict):
                d["custom"] = {**CUSTOM_DEFAULT, **raw["custom"]}
            if isinstance(raw.get("ddays"), list):
                d["ddays"] = raw["ddays"]
        if d["ddays"] is None:
            d["ddays"] = default_ddays()
        if not isinstance(d["collapsed"], dict):
            d["collapsed"] = default_data()["collapsed"]
        for k, v in default_data()["collapsed"].items():
            d["collapsed"].setdefault(k, v)
        if not isinstance(d["todos"], dict):
            d["todos"] = {}
        if not isinstance(d["todos"].get(_today_iso()), list):
            d["todos"][_today_iso()] = default_todos() if self.first_run else []
        if not isinstance(d["timerPrefs"], dict):
            d["timerPrefs"] = {"mode": 25, "customMin": 15}
        d["timerPrefs"].setdefault("mode", 25)
        d["timerPrefs"].setdefault("customMin", 15)
        if d["skin"] not in ("jeondu", "pyeoni", "haemi", "gangi", "somi", "sion", "gani", "custom"):
            d["skin"] = "jeondu"
        self.data = d

    def save(self):
        tmp = self.path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
        except OSError:
            pass

    # ── 오늘 할 일 ──
    def today_todos(self) -> list:
        key = _today_iso()
        if not isinstance(self.data["todos"].get(key), list):
            self.data["todos"][key] = []
        return self.data["todos"][key]

    def ensure_today(self):
        key = _today_iso()
        if not isinstance(self.data["todos"].get(key), list):
            self.data["todos"][key] = []

    # ── 내 스킨 이미지 ──
    def custom_image_file(self) -> str:
        return os.path.join(self.dir, "custom_bg.png")

    def custom_image_path(self) -> str | None:
        p = self.data.get("custom", {}).get("image")
        if p and os.path.isfile(p):
            return p
        return None


def character_pixmap_path(cid: str) -> str:
    return resource_path("assets", "characters", f"{cid}.png")


def app_icon_path() -> str:
    ico = resource_path("assets", "icon.ico")
    if os.path.isfile(ico):
        return ico
    return resource_path("assets", "icon.png")


# ── 윈도우 자동 실행 (HKCU Run) ─────────────────────────
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def is_autostart_supported() -> bool:
    return sys.platform == "win32"


def is_autostart_enabled() -> bool:
    if not is_autostart_supported():
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_READ) as key:
            winreg.QueryValueEx(key, APP_NAME)
            return True
    except OSError:
        return False


def set_autostart(enabled: bool) -> bool:
    if not is_autostart_supported():
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                if getattr(sys, "frozen", False):
                    cmd = f'"{sys.executable}"'
                else:
                    exe = sys.executable
                    script = os.path.abspath(sys.argv[0])
                    cmd = f'"{exe}" "{script}"'
                winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False
