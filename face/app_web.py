"""The web-based face. Loads the React UI in a QWebEngineView window."""
from __future__ import annotations

import sys
from PySide6.QtCore import QUrl, Qt, QTimer
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWidgets import QApplication, QMainWindow
from PySide6.QtWebEngineWidgets import QWebEngineView

from core.config import get_token, load_config


BG = "#0c0c0c"   # --background in face/web/src/index.css


class WebFace(QMainWindow):
    def __init__(self):
        super().__init__()
        cfg = load_config()
        token = get_token()
        host = cfg["brain"]["host"]
        port = int(cfg["brain"]["port"])
        
        url = f"http://{host}:{port}/ui?token={token}"

        self.setWindowTitle(cfg.get("agent_name", "Nova"))
        self.resize(900, 900)

        # a named, on-disk profile: the default one is off-the-record, so everything the UI kept in
        # localStorage (all saved chats) was thrown away every time Nova closed
        from PySide6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage
        from core.config import DATA_DIR
        DATA_DIR.mkdir(exist_ok=True)
        self._profile = QWebEngineProfile("nova", self)
        self._profile.setPersistentStoragePath(str(DATA_DIR / "webview"))
        self._profile.setCachePath(str(DATA_DIR / "webview-cache"))
        self._profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.AllowPersistentCookies)
        self.web = QWebEngineView()
        self.web.setPage(QWebEnginePage(self._profile, self.web))
        self._origin = QUrl(f"http://{host}:{port}")
        page = self.web.page()
        # while resizing, Chromium shows the page background in the not-yet-painted area; the default is
        # white, which flashed against the dark UI on every resize. Match the UI's background instead.
        page.setBackgroundColor(QColor(BG))
        self.setStyleSheet(f"QMainWindow {{ background: {BG}; }}")
        # Live voice needs the microphone; grant it to our own UI only.
        if hasattr(page, "permissionRequested"):  # Qt 6.8+
            page.permissionRequested.connect(self._on_permission)
        else:
            page.featurePermissionRequested.connect(self._on_feature)
        # live voice plays Gemini's audio from websocket messages, not from a click
        from PySide6.QtWebEngineCore import QWebEngineSettings
        page.settings().setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False)
        self.web.setUrl(QUrl(url))
        self.setCentralWidget(self.web)

        # the black-band bug can also strike without any resize (e.g. when a long paste reflows the
        # page), so check now and then that the page's viewport still fills the widget
        self._watch = QTimer(self)
        self._watch.timeout.connect(self._check_viewport)
        self._watch.start(1500)
        # one debounced nudge per burst of resizes: nudging on every resize event while dragging
        # made the page relayout (flash) over and over
        # after a resize settles, check the viewport and nudge only if the black band actually appeared;
        # nudging unconditionally after every resize/move was itself a visible flicker
        self._nudge_timer = QTimer(self)
        self._nudge_timer.setSingleShot(True)
        self._nudge_timer.timeout.connect(self._check_viewport)
        # a mismatch a nudge can't fix (e.g. rounding at fractional scaling) must not be retried
        # every 1.5 s forever: each nudge is a visible relayout
        self._last_bad: tuple[int, int] | None = None

        # the floating head: appears on the desktop when a voice call starts (mic button); tap it to chat
        self.head = None
        if (cfg.get("face") or {}).get("floating_head", True):
            try:
                from face.head import HeadController
                self.head = HeadController(self, page, host, port, token, cfg.get("agent_name", "Nova"))
            except Exception:
                import logging
                logging.getLogger("face").exception("The floating head could not start")

    def _check_viewport(self) -> None:
        if self.isMinimized() or not self.isVisible():
            return
        zoom = self.web.zoomFactor() or 1.0
        want = self.web.height() / zoom

        def got(h) -> None:
            if not isinstance(h, (int, float)) or h <= 0:
                return
            if abs(h - want) <= 4:
                self._last_bad = None
                return
            key = (self.web.height(), int(h))
            if key == self._last_bad:  # already nudged for exactly this state; it didn't help
                return
            self._last_bad = key
            self._nudge()
        self.web.page().runJavaScript("window.innerHeight", 0, got)

    def _nudge(self) -> None:
        # Chromium sometimes keeps the old surface size after maximize/restore on scaled (125%/150%)
        # displays, which leaves a black band under the UI; a 1px resize makes it re-layout
        w, h = self.web.width(), self.web.height()
        self.web.resize(w, h - 1)

        def back() -> None:  # restore on the next tick, so Chromium sees two real size changes
            self.web.resize(w, h)
            self.web.page().runJavaScript("window.dispatchEvent(new Event('resize'))")
        QTimer.singleShot(0, back)

    def closeEvent(self, event) -> None:
        # the page must go before its profile, or Qt warns and may not flush storage to disk
        self._watch.stop()
        page = self.web.page()
        self.web.setPage(None)
        page.deleteLater()
        super().closeEvent(event)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._last_bad = None
        self._nudge_timer.start(300)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == event.Type.WindowStateChange:
            self._last_bad = None
            self._nudge_timer.start(200)
            QTimer.singleShot(700, self._check_viewport)

    def _ours(self, origin: QUrl) -> bool:
        return origin.host() == self._origin.host() and origin.port() == self._origin.port()

    def _on_permission(self, permission) -> None:
        from PySide6.QtWebEngineCore import QWebEnginePermission
        audio = permission.permissionType() == QWebEnginePermission.PermissionType.MediaAudioCapture
        if audio and self._ours(permission.origin()):
            permission.grant()
        else:
            permission.deny()

    def _on_feature(self, origin: QUrl, feature) -> None:
        from PySide6.QtWebEngineCore import QWebEnginePage
        page = self.web.page()
        ok = feature == QWebEnginePage.Feature.MediaAudioCapture and self._ours(origin)
        page.setFeaturePermission(origin, feature, QWebEnginePage.PermissionPolicy.PermissionGrantedByUser if ok
                                  else QWebEnginePage.PermissionPolicy.PermissionDeniedByUser)


def main() -> int:
    # Optional: "face": {"software_render": true} in config.json draws the page without the GPU compositor.
    # Some Windows GPU drivers make QtWebEngine flicker on overlays and fast repaints; this trades a little
    # CPU for a steady picture.
    import os
    try:
        if (load_config().get("face") or {}).get("software_render"):
            flags = os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "")
            os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (flags + " --disable-gpu-compositing --disable-gpu").strip()
    except Exception:
        pass
    # fractional Windows scaling (150%) must pass through unrounded or the page and the window disagree on size
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    win = WebFace()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())