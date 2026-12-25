"""Точка входа: кофейня «Рассвет» — управление заказами и учёт продаж.

Запуск:  python main.py
"""
import datetime
import os
import sys
import traceback

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication, QDialog

# чёткая отрисовка на экранах с масштабированием 125–150 %
os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
if hasattr(QApplication, "setHighDpiScaleFactorRoundingPolicy"):
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)

from app.config import load_config  # noqa: E402
from app.db import Database, DbError  # noqa: E402
from app.ui import theme  # noqa: E402
from app.ui.auth_window import ConnectionDialog, LoginWindow  # noqa: E402
from app.ui.main_window import MainWindow  # noqa: E402
from app.ui.widgets import toast  # noqa: E402


LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "error.log")
_in_hook = False


def excepthook(exc_type, exc, tb):
    """Любая непредвиденная ошибка показывается сообщением, а программа продолжает работу.

    В PyQt5 необработанное исключение в обработчике сигнала по умолчанию
    аварийно завершает приложение — этот перехватчик это предотвращает.
    """
    global _in_hook
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write("\n[{}]\n{}".format(datetime.datetime.now().strftime("%d.%m.%Y %H:%M:%S"), text))
    except Exception:
        pass
    sys.stderr.write(text)
    if _in_hook or QApplication.instance() is None or issubclass(exc_type, KeyboardInterrupt):
        return
    _in_hook = True
    try:
        from app.ui.widgets import show_error
        show_error(QApplication.activeWindow(),
                   "Во время операции произошла непредвиденная ошибка, действие не выполнено.\n\n"
                   "{}: {}\n\nПодробности записаны в файл error.log.".format(exc_type.__name__, exc))
    except Exception:
        pass
    finally:
        _in_hook = False


class Controller:
    def __init__(self, app):
        self.app = app
        self.db = None
        self.login = None
        self.main = None
        self.main_geometry = None

    def start(self):
        cfg = load_config()
        error = ""
        if cfg:
            db = Database(cfg)
            try:
                db.connect(auto_create=True)
                self.db = db
            except DbError as e:
                error = str(e)
        if self.db is None and not self.ask_connection(cfg, error):
            return False
        self.show_login()
        return True

    def ask_connection(self, cfg=None, error=""):
        dlg = ConnectionDialog(cfg, error)
        if dlg.exec_() != QDialog.Accepted:
            return False
        if self.db is not None and self.db is not dlg.db:
            self.db.close()
        self.db = dlg.db
        return True

    def show_login(self):
        self.login = LoginWindow(self.db)
        self.login.logged_in.connect(self.on_login)
        self.login.reconnect_requested.connect(self.on_reconnect)
        self.login.show()

    def on_reconnect(self):
        if self.ask_connection(self.db.cfg if self.db else None):
            old = self.login
            self.show_login()
            old.close()
            toast(self.login, "Подключение к базе установлено")

    def on_login(self, user):
        if self.main is not None:
            return
        try:
            self.main = MainWindow(self.db, user)
        except DbError as e:
            self.main = None
            from app.ui.widgets import show_error
            show_error(self.login, str(e))
            return
        self.main.logout.connect(self.on_logout)
        if self.main_geometry is not None:
            self.main.restoreGeometry(self.main_geometry)
        self.main.show()
        self.login.hide()

    def on_logout(self):
        main, self.main = self.main, None
        self.login.show()
        if main is not None:
            self.main_geometry = main.saveGeometry()
            main.close()
            main.deleteLater()


def main():
    sys.excepthook = excepthook
    app = QApplication(sys.argv)
    app.setApplicationName("Кофейня «Рассвет»")
    app.setQuitOnLastWindowClosed(True)
    theme.pick_font_family()
    app.setFont(theme.font(10))
    app.setStyleSheet(theme.stylesheet())
    ctl = Controller(app)
    if not ctl.start():
        return 0
    code = app.exec_()
    if ctl.db:
        ctl.db.close()
    return code


if __name__ == "__main__":
    sys.exit(main())
