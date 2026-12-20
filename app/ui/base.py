"""Базовый класс страниц."""
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QScrollArea, QVBoxLayout, QWidget

from ..db import DbError
from .widgets import PageHeader, show_error, toast


class Page(QWidget):
    title = ""
    subtitle = ""
    auto_refresh_ms = 0     # >0 — страница периодически обновляется, пока видна

    def __init__(self, db, user, parent=None):
        super().__init__(parent)
        self.db = db
        self.user = user
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(0, 0, 0, 0)
        self.root.setSpacing(18)
        self.header = PageHeader(self.title, self.subtitle)
        self.root.addWidget(self.header)
        self._timer = None
        if self.auto_refresh_ms:
            self._timer = QTimer(self)
            self._timer.timeout.connect(self._auto_refresh)

    # обновление данных
    def refresh(self, silent=False):
        """Перечитать данные из БД. silent=True — фоновое автообновление."""

    def _auto_refresh(self):
        if self.isVisible():
            self.refresh(silent=True)

    def showEvent(self, e):
        super().showEvent(e)
        if self._timer:
            self._timer.start(self.auto_refresh_ms)

    def hideEvent(self, e):
        super().hideEvent(e)
        if self._timer:
            self._timer.stop()

    def stop(self):
        if self._timer:
            self._timer.stop()

    # выполнение действия с обработкой ошибок БД
    def run(self, fn, *args, success=None, **kwargs):
        try:
            result = fn(*args, **kwargs)
        except DbError as e:
            show_error(self, str(e))
            return None
        if success:
            toast(self, success)
        return result if result is not None else True

    @staticmethod
    def scroll(widget):
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QScrollArea.NoFrame)
        area.setWidget(widget)
        return area

    @staticmethod
    def vbox_widget(spacing=12):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 6, 0)
        lay.setSpacing(spacing)
        return w, lay
