#!/usr/bin/env python3
"""웹 미리보기 자동 검수 + 스크린샷 (Playwright)."""
from __future__ import annotations

import functools
import http.server
import os
import socketserver
import sys
import threading
import time

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, "screenshots")
os.makedirs(SHOTS, exist_ok=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def check_overflow(page):
    return page.evaluate("""() => {
      const vw = document.documentElement.clientWidth;
      const bad = [];
      const panel = document.querySelector('#calendarPanel');
      if (panel) {
        const r = panel.getBoundingClientRect();
        if (r.left < -1 || r.right > vw + 1) bad.push(['panel', r.left, r.right, vw]);
        const sc = document.querySelector('#calScroll');
        if (sc && sc.scrollWidth > sc.clientWidth + 1) bad.push(['calScroll-x', sc.scrollWidth, sc.clientWidth]);
      }
      const tb = document.querySelector('.taskbar');
      if (tb.scrollWidth > tb.clientWidth + 1) bad.push(['taskbar', tb.scrollWidth, tb.clientWidth]);
      document.querySelectorAll('.day').forEach(el => {
        const r = el.getBoundingClientRect();
        if (r.left < -1 || r.right > vw + 1) bad.push(['day', el.dataset.date, r.left, r.right]);
      });
      return {bad, docW: document.documentElement.scrollWidth, vw};
    }""")


def main():
    srv, port = serve()
    base = f"http://127.0.0.1:{port}/index.html"
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        # ── 데스크톱 ──
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type in ("error",) else None)
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.goto(base, wait_until="networkidle")
        page.wait_for_timeout(500)
        print("title:", page.title())
        print("calTitle:", page.inner_text("#calTitle"), "| sub:", page.inner_text("#calSub"))
        print("speech:", page.inner_text("#speechText"), "| meta:", page.inner_text("#speechMeta"))
        print("tray:", page.inner_text("#trayTime"), page.inner_text("#trayDate"), page.inner_text("#trayDday"))
        print("desktop overflow:", check_overflow(page))
        page.screenshot(path=os.path.join(SHOTS, "web-desktop.png"))

        # 기본 상호작용: 할 일 하나 체크, D-day 추가
        page.locator("#todoList .todo-item .check").first.click()
        page.fill("#ddayTitle", "수능")
        page.fill("#ddayDate", "2027-11-18")
        page.click("#ddayForm button[type=submit]")
        page.wait_for_timeout(200)
        print("dday count:", page.inner_text("#ddayCount"), "| todo count:", page.inner_text("#todoCount"))
        # 타이머 펼쳐 시작
        page.click('.acc[data-sec="timer"] .acc-head')
        page.click("#timerToggle")
        page.wait_for_timeout(1200)
        print("timer:", page.inner_text("#timerDisplay"), page.inner_text("#timerToggle"))
        page.click("#timerToggle")  # pause
        # 알림 미리보기
        page.click('.acc[data-sec="alarm"] .acc-head')
        page.click("#previewToastBtn")
        page.wait_for_timeout(350)
        page.screenshot(path=os.path.join(SHOTS, "web-desktop-features.png"))
        print("toasts:", page.locator("#toastStack .toast").count())
        page.click("#toastStack .toast-close")
        # 스킨 변경(시온) + 꾸미기 펼침
        page.click('.acc[data-sec="skin"] .acc-head')
        page.click('[data-skin-id="sion"]')
        page.wait_for_timeout(300)
        print("skin badge:", page.inner_text("#skinBadge"), "| speech:", page.inner_text("#speechText"))
        page.screenshot(path=os.path.join(SHOTS, "web-desktop-sion.png"))
        # 바탕화면 7남매 라인업 클릭으로 스킨 변경
        page.click('.lineup-char[data-skin-id="haemi"]')
        page.wait_for_timeout(200)
        print("lineup skin:", page.inner_text("#skinBadge"))
        # 한글 달력: 2027년 2월 이동해서 설날·대체공휴일 확인
        page.click("#todayBtn")
        page.click("#nextBtn"); page.click("#nextBtn")
        page.wait_for_timeout(200)
        print("after 2x next:", page.inner_text("#calTitle"))
        page.evaluate("document.getElementById('calScroll').scrollTop = 0")
        page.screenshot(path=os.path.join(SHOTS, "web-desktop-feb2027.png"))
        # 다크 모드
        page.click("#darkToggle")
        page.wait_for_timeout(300)
        page.click('[data-skin-id="jeondu"]')
        page.click("#todayBtn")
        page.wait_for_timeout(250)
        page.screenshot(path=os.path.join(SHOTS, "web-desktop-dark.png"))
        print("desktop dark overflow:", check_overflow(page))
        # 닫힘 상태
        page.click("#darkToggle")
        page.click("#closeBtn")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(SHOTS, "web-desktop-closed.png"))
        page.click("#trayClock")
        page.wait_for_timeout(300)
        print("reopened:", page.evaluate("document.getElementById('app').classList.contains('panel-open')"))

        # ── 모바일 ──
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
        m = mctx.new_page()
        m.on("pageerror", lambda e: errors.append(f"mobile pageerror: {e}"))
        m.goto(base, wait_until="networkidle")
        m.wait_for_timeout(500)
        print("mobile overflow:", check_overflow(m))
        m.screenshot(path=os.path.join(SHOTS, "web-mobile.png"))
        m.locator("#calScroll").evaluate("el => el.scrollTop = 380")
        m.wait_for_timeout(200)
        m.screenshot(path=os.path.join(SHOTS, "web-mobile-scrolled.png"))
        # 모바일에서 꾸미기 열기
        m.click('.acc[data-sec="skin"] .acc-head')
        m.wait_for_timeout(250)
        m.locator(".acc[data-sec='skin']").scroll_into_view_if_needed()
        m.wait_for_timeout(150)
        m.screenshot(path=os.path.join(SHOTS, "web-mobile-skin.png"))
        print("mobile overflow after:", check_overflow(m))
        browser.close()
    if errors:
        print("ERRORS:")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    print("no console/page errors")


if __name__ == "__main__":
    main()
