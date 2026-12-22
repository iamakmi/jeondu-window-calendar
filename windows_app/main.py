"""전두 유니버스 윈도우 달력 — 실행 진입점 (PyQt6).

작업 표시줄 오른쪽 아래(시계 자리)에 항상 위 캐릭터 날짜칸이 떠 있고,
클릭하면 전두 유니버스 팝업 달력이 열립니다. 트레이 아이콘으로도 제어할 수 있어요.
"""
from __future__ import annotations

import datetime as _dt
import os
import sys

from PyQt6.QtCore import QEvent, QObject, QPoint, QTimer, Qt
from PyQt6.QtGui import QAction, QFont, QIcon
from PyQt6.QtWidgets import (QApplication, QDialog, QMenu, QSystemTrayIcon)

# 소스 실행 시 같은 폴더의 모듈을 찾도록 (PyInstaller 는 pathex 로 처리)
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import calendar_core as core  # noqa: E402
from store import (Store, app_icon_path, is_autostart_enabled, is_autostart_supported, set_autostart)  # noqa: E402
from theme import app_qss, palette  # noqa: E402
from widgets import CharacterClockWidget, PopupCalendar, ToastManager  # noqa: E402


class JeonduCalendarApp(QObject):
    def __init__(self, app: QApplication):
        super().__init__()
        self.app = app
        self.store = Store()
        self.pal = palette(self.store.data["skin"], self.store.data["custom"], self.store.data["dark"])
        self.toasts = ToastManager(self.store)

        self.clock = CharacterClockWidget(self.store)
        self.popup = PopupCalendar(self.store)
        self.popup.hide()

        self.clock.clicked.connect(self.on_clock_clicked)
        self.clock.moved.connect(self.on_clock_moved)
        self.clock.context_menu_requested.connect(self.show_clock_menu)
        self.popup.toast_requested.connect(self.toasts.show_toast)
        self.popup.changed.connect(self.on_state_changed)
        self.popup.reposition_requested.connect(self.on_popup_resize)

        self._apply_app_theme()
        self._restore_clock_position()

        # 시계 1초마다 갱신 (시간·날짜·D-day·자정 넘김)
        self.clock_q = QTimer()
        self.clock_q.setInterval(1000)
        self.clock_q.timeout.connect(self.clock.refresh)
        self.clock_q.start()

        # 트레이 아이콘
        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(QIcon(app_icon_path()), app)
            self.tray.setToolTip("전두 유니버스 윈도우 달력")
            self.menu = self._build_menu()
            self.tray.setContextMenu(self.menu)
            self.tray.activated.connect(self.on_tray_activated)
            self.tray.show()
        else:
            self.menu = self._build_menu()

        app.installEventFilter(self)
        app.applicationStateChanged.connect(self.on_app_state_changed)

    # ── 테마 ──
    def _apply_app_theme(self):
        self.pal = palette(self.store.data["skin"], self.store.data["custom"], self.store.data["dark"])
        self.app.setStyleSheet(app_qss(self.pal))

    def on_state_changed(self):
        self._apply_app_theme()
        self.clock.refresh()
        if self.popup.isVisible():
            self.popup.fit_height()
            self.place_popup()

    # ── 위치 ──
    def default_clock_position(self) -> QPoint:
        scr = QApplication.primaryScreen()
        if not scr:
            return QPoint(100, 100)
        ag = scr.availableGeometry()
        return QPoint(ag.right() - self.clock.width() - 10, ag.bottom() - self.clock.height() - 6)

    def _restore_clock_position(self):
        pos = self.store.data.get("pos")
        target = None
        if isinstance(pos, (list, tuple)) and len(pos) == 2:
            try:
                p = QPoint(int(pos[0]), int(pos[1]))
                # 어느 화면이든 보이는 위치면 복원
                for scr in QApplication.screens():
                    g = scr.availableGeometry()
                    if g.adjusted(-self.clock.width() + 30, 0, -30, -10).contains(p):
                        target = p
                        break
            except Exception:
                target = None
        if target is None:
            target = self.default_clock_position()
        self.clock.move(target)
        self.clock.show()

    def reset_clock_position(self):
        pos = self.default_clock_position()
        self.clock.move(pos)
        self.store.data["pos"] = [pos.x(), pos.y()]
        self.store.save()
        if self.popup.isVisible():
            self.place_popup()

    def on_clock_moved(self, pos: QPoint):
        self.store.data["pos"] = [pos.x(), pos.y()]
        self.store.save()
        if self.popup.isVisible():
            self.place_popup()

    def place_popup(self):
        w = self.popup.width()
        h = self.popup.height()
        scr = QApplication.screenAt(self.clock.geometry().center()) or QApplication.primaryScreen()
        if not scr:
            return
        ag = scr.availableGeometry()
        x = self.clock.x() + self.clock.width() - w + 12
        x = max(ag.left() + 6, min(x, ag.right() - w - 6))
        y = self.clock.y() - h - 2
        if y < ag.top() + 6:
            y = ag.top() + 6
        self.popup.move(x, y)

    # ── 열기 / 닫기 ──
    def on_clock_clicked(self, was_open: bool):
        if was_open or self.popup.isVisible():
            self.hide_popup()
        else:
            self.show_popup()

    def show_popup(self):
        self.popup.today = _dt.date.today()
        self.popup.refresh_all()
        self.popup.fit_height()
        self.place_popup()
        self.popup.show()
        self.popup.raise_()
        self.popup.activateWindow()
        self.clock.popup_open = True
        self.clock.update()
        if self.tray:
            act = self._menu_open_action
            if act:
                act.setText("달력 숨기기")

    def hide_popup(self):
        if self.popup.isVisible():
            self.popup.hide()
        self.clock.popup_open = False
        self.clock.update()
        if self.tray and getattr(self, "_menu_open_action", None):
            self._menu_open_action.setText("달력 열기")

    def toggle_popup(self):
        if self.popup.isVisible():
            self.hide_popup()
        else:
            self.show_popup()

    def on_popup_resize(self):
        if self.popup.isVisible():
            self.popup.fit_height()
            self.place_popup()

    def on_tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.toggle_popup()

    # ── 포커스 아웃 시 닫기 ──
    def on_app_state_changed(self, state):
        if state == Qt.ApplicationState.ApplicationInactive:
            QTimer.singleShot(120, self._maybe_hide_on_blur)

    def _maybe_hide_on_blur(self):
        if not self.popup.isVisible():
            return
        aw = QApplication.activeWindow()
        if aw is None:
            self.hide_popup()
            return
        if aw is self.popup or aw is self.clock or self.popup.isAncestorOf(aw):
            return
        # 색 고르기·날짜 달력·파일 고르기 대화상자는 팝업의 일부로 간주
        if isinstance(aw, QDialog) or (aw.parent() is not None and self.popup.isAncestorOf(aw)):
            return
        if aw.windowFlags() & Qt.WindowType.Popup:
            return
        self.hide_popup()

    def eventFilter(self, obj, event):
        # 팝업 자체가 닫히면(숨김) 시계 위젯 상태 갱신
        if obj is self.popup and event.type() == QEvent.Type.Hide:
            QTimer.singleShot(0, self._sync_after_hide)
        return super().eventFilter(obj, event)

    def _sync_after_hide(self):
        self.clock.popup_open = self.popup.isVisible()
        self.clock.update()
        if hasattr(self, "_menu_open_action") and self._menu_open_action:
            self._menu_open_action.setText("달력 열기" if not self.popup.isVisible() else "달력 숨기기")

    # ── 메뉴 ──
    def _build_menu(self) -> QMenu:
        menu = QMenu()
        self._menu_open_action = QAction("달력 열기", menu)
        self._menu_open_action.triggered.connect(self.toggle_popup)
        menu.addAction(self._menu_open_action)
        reset = QAction("위치 초기화", menu)
        reset.triggered.connect(self.reset_clock_position)
        menu.addAction(reset)
        menu.addSeparator()
        self._autostart_action = QAction("윈도우 시작 시 자동 실행", menu)
        self._autostart_action.setCheckable(True)
        self._autostart_action.setChecked(is_autostart_enabled())
        self._autostart_action.setEnabled(is_autostart_supported())
        if not is_autostart_supported():
            self._autostart_action.setToolTip("윈도우에서만 사용할 수 있어요")
        self._autostart_action.triggered.connect(self.on_autostart_toggled)
        menu.addAction(self._autostart_action)
        menu.addSeparator()
        quit_action = QAction("종료", menu)
        quit_action.triggered.connect(self.quit)
        menu.addAction(quit_action)
        return menu

    def on_autostart_toggled(self, checked: bool):
        ok = set_autostart(checked)
        if not ok:
            self._autostart_action.setChecked(is_autostart_enabled())

    def show_clock_menu(self, global_pos: QPoint):
        menu = self._build_menu()
        menu.exec(global_pos)

    def quit(self):
        self.store.save()
        if self.tray:
            self.tray.hide()
        self.popup.hide()
        self.clock.hide()
        QApplication.instance().quit()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("전두 유니버스 윈도우 달력")
    app.setApplicationDisplayName("전두 유니버스 윈도우 달력")
    app.setOrganizationName("JeonduUniverse")
    app.setWindowIcon(QIcon(app_icon_path()))
    app.setQuitOnLastWindowClosed(False)
    f = QFont("Malgun Gothic")
    f.setFamilies(["Malgun Gothic", "Noto Sans CJK KR", "Apple SD Gothic Neo", "Segoe UI"])
    f.setPointSize(10)
    app.setFont(f)

    controller = JeonduCalendarApp(app)  # noqa: F841  (참조 유지)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
