#!/usr/bin/env python3
"""윈도우 앱(PyQt6) 오프스크린 자동 검수 + 스크린샷.

리눅스에서도 QT_QPA_PLATFORM=offscreen 으로 UI 를 그려 확인할 수 있습니다.
(실제 윈도우 동작은 GitHub Actions 의 windows-latest 빌드/실행으로 확인)

실행 예:
  QT_QPA_PLATFORM=offscreen APPDATA=/tmp/jeondu_appdata python3 tools/qa_windows.py
"""
from __future__ import annotations

import datetime as _dt
import os
import sys
import tempfile
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["APPDATA"] = tempfile.mkdtemp(prefix="jeondu_appdata_")

# 윈도우 CI 콘솔(cp1252)에서도 한글·이모지 로그가 깨지지 않게
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "windows_app"))
SHOTS = os.path.join(ROOT, "screenshots")
WORK = os.path.join(tempfile.gettempdir(), "jeondu_win_qa")
os.makedirs(SHOTS, exist_ok=True)
os.makedirs(WORK, exist_ok=True)

from PyQt6.QtCore import QDate, QTime, Qt, QDateTime  # noqa: E402
from PyQt6.QtGui import QIcon, QPixmap  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv)

import calendar_core as core  # noqa: E402
from store import Store  # noqa: E402
from widgets import CharacterClockWidget, PopupCalendar, avatar_pixmap_for  # noqa: E402

FAILS = []


def check(cond, msg):
    print(("  ok  " if cond else " FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def settle(ms=80):
    t0 = time.time()
    while (time.time() - t0) * 1000 < ms:
        app.processEvents()


def save_composite(pm: QPixmap, out_name: str, top: str, bottom: str, pad: int = 26, taskbar: bool = False):
    from PIL import Image
    raw = os.path.join(WORK, out_name + ".raw.png")
    pm.save(raw, "PNG")
    fg = Image.open(raw).convert("RGBA")
    W = fg.width + pad * 2
    H = fg.height + pad * 2 + (46 if taskbar else 0)
    bg = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    px = bg.load()
    ct, cb = tuple(int(top[i:i + 2], 16) for i in (1, 3, 5)), tuple(int(bottom[i:i + 2], 16) for i in (1, 3, 5))
    for y in range(H):
        t = y / max(1, H - 1)
        c = tuple(int(ct[i] + (cb[i] - ct[i]) * t) for i in range(3)) + (255,)
        for x in range(W):
            px[x, y] = c
    if taskbar:
        from PIL import ImageDraw
        d = ImageDraw.Draw(bg, "RGBA")
        ty = H - 46
        d.rectangle([0, ty, W, H], fill=(252, 250, 246, 200))
        d.line([0, ty, W, ty], fill=(0, 0, 0, 26))
    bg.alpha_composite(fg, (pad, pad))
    bg.convert("RGB").save(os.path.join(SHOTS, out_name))


def main():
    store = Store()
    clock = CharacterClockWidget(store)
    pop = PopupCalendar(store)
    toasts = []
    pop.toast_requested.connect(lambda t, x: toasts.append((t, x)))

    print("== 초기 상태 ==")
    check(clock.dday_text == "D-3", f"clock dday badge = {clock.dday_text!r} (D-3 expected for 크리스마스)")
    check(pop.title_lbl.text() == f"{_dt.date.today().year}년 {_dt.date.today().month}월", f"title = {pop.title_lbl.text()}")
    check(pop.sec["dday"]["badge"].text() == "2", "dday badge 2")
    check(pop.sec["todo"]["badge"].text() == "0/3", f"todo badge = {pop.sec['todo']['badge'].text()}")

    # 기본 화면 (D-day · 오늘 할 일 열림)
    pop.fit_height(max_h=800)
    pop.show()
    settle(120)
    save_composite(pop.grab(), "windows-popup.png", "#FFE9AE", "#FFD478", pad=26)
    save_composite(clock.grab(), "windows-clock.png", "#FFE3A0", "#FFD074", pad=18, taskbar=True)

    print("== D-day 추가/수정/삭제 ==")
    pop.dday_title_edit.setText("수능")
    pop.dday_date_edit.setDate(QDate(2027, 11, 18))
    pop.add_dday()
    settle()
    check(any(d["title"] == "수능" for d in store.data["ddays"]), "D-day 추가")
    check(pop.sec["dday"]["badge"].text() == "3", "dday badge 3")
    rid = next(d["id"] for d in store.data["ddays"] if d["title"] == "수능")
    pop.start_edit_dday(rid)
    settle()
    pop.edit_title.setText("수능 시험")
    pop.edit_date.setDate(QDate(2027, 11, 19))
    pop.save_edit_dday(rid)
    settle()
    check(any(d["title"] == "수능 시험" and d["date"] == "2027-11-19" for d in store.data["ddays"]), "D-day 수정")
    pop.delete_dday(rid)
    settle()
    check(len(store.data["ddays"]) == 2, "D-day 삭제")

    print("== 오늘 할 일 ==")
    pop.todo_input.setText("전두 달력 사용해 보기")
    pop.add_todo()
    settle()
    check(pop.sec["todo"]["badge"].text() == "0/4", f"todo 0/4 → {pop.sec['todo']['badge'].text()}")
    tid = store.today_todos()[-1]["id"]
    pop.toggle_todo(tid)
    settle()
    check(pop.sec["todo"]["badge"].text() == "1/4", f"todo 1/4 → {pop.sec['todo']['badge'].text()}")
    pop.delete_todo(tid)
    settle()
    check(pop.sec["todo"]["badge"].text() == "0/3", "todo 삭제")

    print("== 달력 이동 / 날짜 선택 ==")
    pop.next_btn.click()
    pop.next_btn.click()
    settle()
    check(pop.title_lbl.text() == "2027년 2월", f"2027년 2월로 이동 → {pop.title_lbl.text()}")
    check(pop.sub_lbl.text() == "음력 1월", f"음력 1월 → {pop.sub_lbl.text()}")
    feb_cells = [c.data for c in pop.cells if c.data and c.data["date"].year == 2027 and c.data["date"].month == 2]
    hols = {c["date"].isoformat(): c["holiday_short"] for c in feb_cells if c["holiday"]}
    check(hols.get("2027-02-07") == "설날" and hols.get("2027-02-09") == "대체", f"2027-02 공휴일 {hols}")
    pop.on_day_clicked(_dt.date(2027, 2, 9))
    settle()
    check("대체공휴일" in pop.detail_lbl.text(), "선택 날짜 상세에 대체공휴일")
    save_composite(pop.grab(), "windows-popup-feb2027.png", "#DFEDFF", "#B9D8FF", pad=26)
    pop.go_today()
    settle()
    check(pop.title_lbl.text() == f"{_dt.date.today().year}년 {_dt.date.today().month}월", "오늘 버튼")

    print("== 타이머 ==")
    pop.toggle_section("timer")
    settle()
    pop.timer_btns[5].click()
    settle()
    check(pop.timer["remaining"] == 300 and pop.timer["mode"] == 5, "5분 휴식 모드")
    pop.timer_toggle.click()
    settle()
    check(pop.timer["running"] and pop.timer_toggle.text() == "일시정지", "타이머 시작")
    # 1초 남은 것처럼 만들고 tick → 완료
    pop.timer["endAt"] = time.time() - 0.01
    pop.tick_timer()
    settle()
    check(not pop.timer["running"] and pop.timer["remaining"] == 300, "타이머 완료 후 리셋")
    check(any("타이머" in t[0] for t in toasts), f"타이머 완료 토스트 {toasts[-1:]}")
    pop.custom_spin.setValue(42)
    pop.timer_btns["custom"].click()
    settle()
    check(pop.timer["remaining"] == 42 * 60, f"직접 42분 → {pop.timer['remaining']}")
    pop.timer_btns[25].click()
    settle()

    print("== 알림 말풍선 ==")
    pop.toggle_section("alarm")
    settle()
    toasts.clear()
    pop.alarm_text.setText("물 마시기")
    pop.add_quick_alarm(1)
    settle()
    check(len(store.data["reminders"]) == 1 and pop.sec["alarm"]["badge"].text() == "1", "알림 예약")
    store.data["reminders"][-1]["at"] = int(time.time() * 1000) - 1000
    pop.check_alarms()
    settle()
    check(store.data["reminders"][-1]["fired"] is True, "알림 울림 처리")
    check(any("물 마시기" == t[1] for t in toasts), f"알림 토스트 {toasts}")
    pop.alarm_text.setText("")
    pop.preview_toast()
    settle()
    check(len(toasts) >= 2, "미리보기 토스트")

    print("== 스킨 / 다크 모드 / 내 스킨 ==")
    pop.toggle_section("skin")
    settle()
    pop.on_skin_clicked("sion")
    settle()
    check(store.data["skin"] == "sion" and pop.sec["skin"]["badge"].text() == "시온", "시온 스킨")
    check(pop.pal["accent"] == "#B58BE8", "시온 팔레트")
    pop.fit_height(max_h=800)
    settle()
    # 스크롤을 아래(스킨 영역)로 내려서 캡처
    pop.scroll.verticalScrollBar().setValue(pop.scroll.verticalScrollBar().maximum())
    settle()
    save_composite(pop.grab(), "windows-popup-sion.png", "#EFE4FF", "#D5BEFF", pad=26)
    pop.scroll.verticalScrollBar().setValue(0)
    pop.set_dark(True)
    settle()
    check(store.data["dark"] and pop.dark_btn.text() == "☀", "다크 모드 ON")
    pop.on_skin_clicked("jeondu")
    pop.toggle_section("timer")
    pop.toggle_section("alarm")
    settle()
    pop.fit_height(max_h=800)
    settle()
    save_composite(pop.grab(), "windows-popup-dark.png", "#3a3024", "#17130d", pad=26)
    # 내 스킨: 색 + 이미지
    pop.set_dark(False)
    store.data["custom"]["bg"] = "#E8F4FF"
    store.data["custom"]["accent"] = "#4C8DF6"
    sub = os.path.join(WORK, "sub")
    from PIL import Image as _I
    _I.new("RGB", (640, 480), (60, 120, 200)).save(os.path.join(WORK, "bg.png"))
    pm = QPixmap(os.path.join(WORK, "bg.png"))
    pm.save(store.custom_image_file(), "PNG")
    store.data["custom"]["image"] = store.custom_image_file()
    pop.on_skin_clicked("custom")
    settle()
    check(store.data["skin"] == "custom" and pop.sec["skin"]["badge"].text() == "내 스킨", "내 스킨 적용")
    check(not avatar_pixmap_for(store.data, 52).isNull(), "내 스킨 아바타 픽스맵")
    pop.fit_height(max_h=800)
    settle()
    save_composite(pop.grab(), "windows-popup-custom.png", "#DFEDFF", "#B9D8FF", pad=26)
    pop.clear_image()
    pop.on_skin_clicked("jeondu")
    settle()

    print("== Accordion 상태 저장 ==")
    assert store.data["collapsed"]["skin"] is False
    with open(store.path, "r", encoding="utf-8") as f:
        check("jeondu" in f.read(), "JSON 파일 저장 확인")

    print("== 메인 컨트롤러 생성 ==")
    import main as app_main
    ctrl = app_main.JeonduCalendarApp(app)
    settle()
    check(ctrl.clock.isVisible(), "시계 위젯 표시")
    ctrl.show_popup()
    settle()
    check(ctrl.popup.isVisible(), "팝업 열기")
    ctrl.hide_popup()
    settle()
    check(not ctrl.popup.isVisible() and not ctrl.clock.popup_open, "팝업 닫기")
    ctrl.clock_q.stop()
    ctrl.popup.timer_q.stop()
    ctrl.popup.second_q.stop()
    ctrl.clock.hide()
    ctrl.popup.hide()

    print("== 토스트 위젯 캡처 ==")
    from widgets import ToastWindow
    from theme import palette
    pal = palette("jeondu", store.data["custom"], False)
    tw = ToastWindow("🔔 알림 말풍선", "물 마시기 — 알림 말풍선이 도착했어요!", pal, avatar_pixmap_for({"skin": "jeondu"}, 80))
    tw.show()
    settle(80)
    save_composite(tw.grab(), "windows-toast.png", "#FFE9AE", "#FFD478", pad=20)
    tw.hide()

    print()
    if FAILS:
        print(f"FAILED {len(FAILS)}:")
        for f in FAILS:
            print(" -", f)
        sys.exit(1)
    print("ALL WINDOWS APP CHECKS PASSED")


if __name__ == "__main__":
    main()
