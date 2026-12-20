"""Окно подключения к БД и окно входа / регистрации."""
from PyQt5.QtCore import QRectF, Qt, pyqtSignal
from PyQt5.QtGui import QBrush, QColor, QLinearGradient, QPainter
from PyQt5.QtWidgets import (QApplication, QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
                             QPushButton, QSizePolicy, QSpinBox, QStackedWidget, QVBoxLayout, QWidget)

from .. import services as S
from ..config import DEFAULTS, save_config
from ..db import Database, DbError
from . import theme as T
from .widgets import add_shadow, button, icon, label

BRAND = "Рассвет"


# ================================================================ подключение к БД
class ConnectionDialog(QDialog):
    def __init__(self, cfg=None, error="", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Подключение к PostgreSQL")
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        self.setMinimumWidth(460)
        self.db = None
        cfg = dict(cfg or DEFAULTS)

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 26, 28, 24)
        root.setSpacing(12)
        head = QHBoxLayout()
        ic = QLabel()
        ic.setPixmap(icon("fa5s.database", T.ACCENT).pixmap(30, 30))
        head.addWidget(ic)
        box = QVBoxLayout()
        box.setSpacing(0)
        box.addWidget(label("Подключение к базе данных", "sectionTitle"))
        box.addWidget(label("Если базы ещё нет, она будет создана и заполнена автоматически", "muted",
                            wrap=True))
        head.addLayout(box, 1)
        root.addLayout(head)

        def field(title, value, echo=False):
            root.addWidget(label(title, "small"))
            e = QLineEdit(str(value))
            e.setObjectName("authInput")
            if echo:
                e.setEchoMode(QLineEdit.Password)
            root.addWidget(e)
            return e

        row = QHBoxLayout()
        col1, col2 = QVBoxLayout(), QVBoxLayout()
        col1.addWidget(label("Сервер", "small"))
        self.host = QLineEdit(cfg["host"])
        self.host.setObjectName("authInput")
        col1.addWidget(self.host)
        col2.addWidget(label("Порт", "small"))
        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(int(cfg["port"]))
        self.port.setFixedWidth(110)
        col2.addWidget(self.port)
        row.addLayout(col1, 1)
        row.addLayout(col2)
        root.addLayout(row)
        self.user = field("Пользователь PostgreSQL", cfg["user"])
        self.password = field("Пароль", cfg["password"], echo=True)
        self.dbname = field("Имя базы данных", cfg["dbname"])

        self.status = label(error, wrap=True)
        self._set_status(error, error=True)
        root.addWidget(self.status)

        btns = QHBoxLayout()
        btns.addStretch(1)
        btns.addWidget(button("Выход", slot=self.reject))
        self.ok = button("Подключиться", "primary", "fa5s.plug", slot=self.try_connect)
        self.ok.setDefault(True)
        btns.addWidget(self.ok)
        root.addLayout(btns)

    def _set_status(self, text, error=False):
        self.status.setText(text)
        self.status.setVisible(bool(text))
        color = T.DANGER if error else T.MUTED
        bg = T.DANGER_SOFT if error else T.SURFACE_ALT
        self.status.setStyleSheet("color: {}; background: {}; border-radius: 10px; padding: 10px 12px;"
                                  .format(color, bg))

    def _progress(self, text):
        self._set_status(text)
        QApplication.processEvents()

    def try_connect(self):
        cfg = {"host": self.host.text().strip() or "localhost", "port": str(self.port.value()),
               "user": self.user.text().strip(), "password": self.password.text(),
               "dbname": self.dbname.text().strip() or DEFAULTS["dbname"]}
        self.ok.setEnabled(False)
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            self._progress("Подключение…")
            db = Database(cfg)
            created = db.connect(auto_create=True, progress=self._progress)
            save_config(cfg)
            self.db = db
            self.created = created
            self.accept()
        except DbError as e:
            self._set_status(str(e), error=True)
        except Exception as e:  # неожиданные ошибки тоже показываем
            self._set_status("Ошибка: {}".format(e), error=True)
        finally:
            QApplication.restoreOverrideCursor()
            self.ok.setEnabled(True)


# ================================================================ окно входа
class LoginWindow(QWidget):
    """Окно входа и регистрации: карточка по центру на «кофейном» градиентном фоне."""
    logged_in = pyqtSignal(dict)
    reconnect_requested = pyqtSignal()

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.setObjectName("loginRoot")
        self.setWindowTitle("{} — вход".format(BRAND))
        self.resize(1080, 720)
        self.setMinimumSize(640, 640)

        root = QVBoxLayout(self)
        root.setContentsMargins(30, 24, 30, 18)
        root.setSpacing(0)
        root.addStretch(1)

        brand = QHBoxLayout()
        brand.setSpacing(12)
        brand.addStretch(1)
        logo = QLabel()
        logo.setFixedSize(48, 48)
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet("background: rgba(255,255,255,0.14); border-radius: 14px;")
        logo.setPixmap(icon("fa5s.coffee", "#FFFFFF").pixmap(24, 24))
        brand.addWidget(logo)
        name = QLabel(BRAND)
        name.setStyleSheet("color: white; font-size: 22pt; font-weight: 700; background: transparent;")
        brand.addWidget(name)
        brand.addStretch(1)
        root.addLayout(brand)
        root.addSpacing(22)

        card = QFrame()
        card.setObjectName("card")
        card.setFixedWidth(420)
        add_shadow(card, blur=50, dy=14, alpha=90)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(34, 26, 34, 30)
        cl.setSpacing(10)

        tabs = QHBoxLayout()
        self.tab_login = self._tab("Вход")
        self.tab_reg = self._tab("Регистрация")
        tabs.addWidget(self.tab_login)
        tabs.addWidget(self.tab_reg)
        tabs.addStretch(1)
        cl.addLayout(tabs)
        cl.addSpacing(8)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._login_page())
        self.stack.addWidget(self._register_page())
        cl.addWidget(self.stack)

        self.error = label("", wrap=True)
        self.error.setStyleSheet("color: {}; background: {}; border-radius: 10px; padding: 9px 12px;"
                                 .format(T.DANGER, T.DANGER_SOFT))
        self.error.hide()
        cl.addWidget(self.error)
        root.addWidget(card, 0, Qt.AlignHCenter)
        root.addStretch(1)

        bottom = QHBoxLayout()
        bottom.addStretch(1)
        settings = button("Настройки подключения", "ghost", "fa5s.database", "#E9D9CB",
                          slot=self.reconnect_requested.emit)
        settings.setStyleSheet("QPushButton { color: #E9D9CB; background: transparent; border: none; }"
                               "QPushButton:hover { color: white; background: rgba(255,255,255,0.12); }")
        bottom.addWidget(settings)
        root.addLayout(bottom)

        self.tab_login.clicked.connect(lambda: self._switch(0))
        self.tab_reg.clicked.connect(lambda: self._switch(1))
        self._switch(0)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        g = QLinearGradient(r.topLeft(), r.bottomRight())
        g.setColorAt(0, QColor("#2A1E17"))
        g.setColorAt(0.55, QColor("#4A2F20"))
        g.setColorAt(1, QColor("#A9622F"))
        p.fillRect(r, QBrush(g))
        p.setPen(Qt.NoPen)
        side = max(r.width(), r.height())
        p.setBrush(QColor(255, 255, 255, 12))
        p.drawEllipse(QRectF(r.width() - side * 0.45, -side * 0.25, side * 0.7, side * 0.7))
        p.setBrush(QColor(255, 210, 160, 20))
        p.drawEllipse(QRectF(-side * 0.25, r.height() - side * 0.35, side * 0.6, side * 0.6))
        # «кофейные зёрна»
        p.setBrush(QColor(255, 255, 255, 18))
        for cx, cy, s in ((0.12, 0.2, 40), (0.2, 0.3, 24), (0.86, 0.72, 44), (0.78, 0.84, 26)):
            p.save()
            p.translate(r.width() * cx, r.height() * cy)
            p.rotate(-30)
            p.drawEllipse(QRectF(-s / 2, -s * 0.7, s, s * 1.4))
            p.restore()

    def _tab(self, text):
        b = QPushButton(text)
        b.setObjectName("tab")
        b.setCheckable(True)
        b.setCursor(Qt.PointingHandCursor)
        return b

    def _switch(self, idx):
        # высота карточки подстраивается под активную вкладку
        for i in range(self.stack.count()):
            self.stack.widget(i).setSizePolicy(QSizePolicy.Preferred,
                                               QSizePolicy.Preferred if i == idx else QSizePolicy.Ignored)
        self.stack.setCurrentIndex(idx)
        self.tab_login.setChecked(idx == 0)
        self.tab_reg.setChecked(idx == 1)
        self.error.hide()
        (self.l_login if idx == 0 else self.r_last).setFocus()

    def _input(self, placeholder, icon_name, password=False, max_len=None):
        e = QLineEdit()
        e.setObjectName("authInput")
        e.setPlaceholderText(placeholder)
        if max_len:
            e.setMaxLength(max_len)
        e.addAction(icon(icon_name, T.MUTED), QLineEdit.LeadingPosition)
        if password:
            e.setEchoMode(QLineEdit.Password)
            act = e.addAction(icon("fa5s.eye", T.MUTED), QLineEdit.TrailingPosition)
            act.setToolTip("Показать пароль")

            def toggle():
                hidden = e.echoMode() == QLineEdit.Password
                e.setEchoMode(QLineEdit.Normal if hidden else QLineEdit.Password)
                act.setIcon(icon("fa5s.eye-slash" if hidden else "fa5s.eye", T.MUTED))
            act.triggered.connect(toggle)
        return e

    def _login_page(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        self.l_login = self._input("Логин", "fa5s.user", max_len=50)
        self.l_pass = self._input("Пароль", "fa5s.lock", password=True, max_len=100)
        lay.addWidget(self.l_login)
        lay.addWidget(self.l_pass)
        lay.addSpacing(6)
        self.login_btn = button("Войти", "primary", "fa5s.arrow-right", slot=self.do_login)
        self.login_btn.setMinimumHeight(44)
        lay.addWidget(self.login_btn)
        self.l_pass.returnPressed.connect(self.do_login)
        self.l_login.returnPressed.connect(self.l_pass.setFocus)
        return w

    def _register_page(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        self.r_last = self._input("Фамилия", "fa5s.id-card", max_len=40)
        self.r_first = self._input("Имя", "fa5s.id-card", max_len=40)
        self.r_middle = self._input("Отчество (необязательно)", "fa5s.id-card", max_len=40)
        self.r_phone = self._input("Телефон (необязательно)", "fa5s.phone", max_len=20)
        self.r_login = self._input("Логин", "fa5s.user", max_len=50)
        self.r_pass = self._input("Пароль, не менее 5 символов", "fa5s.lock", password=True, max_len=100)
        self.reg_fields = (self.r_last, self.r_first, self.r_middle, self.r_phone, self.r_login, self.r_pass)
        for i, e in enumerate(self.reg_fields):
            lay.addWidget(e)
            if i + 1 < len(self.reg_fields):
                e.returnPressed.connect(self.reg_fields[i + 1].setFocus)
        lay.addSpacing(6)
        self.reg_btn = button("Зарегистрироваться", "primary", "fa5s.user-plus", slot=self.do_register)
        self.reg_btn.setMinimumHeight(44)
        lay.addWidget(self.reg_btn)
        self.r_pass.returnPressed.connect(self.do_register)
        return w

    def _show_error(self, text):
        self.error.setText(text)
        self.error.show()

    def do_login(self):
        try:
            user = S.authenticate(self.db, self.l_login.text(), self.l_pass.text())
            S.load_reference(self.db)
        except DbError as e:
            self._show_error(str(e))
            return
        self.l_pass.clear()
        self.error.hide()
        self.logged_in.emit(user)

    def do_register(self):
        try:
            user = S.register_client(self.db, self.r_login.text(), self.r_pass.text(), self.r_last.text(),
                                     self.r_first.text(), self.r_middle.text(), self.r_phone.text())
            S.load_reference(self.db)
        except DbError as e:
            self._show_error(str(e))
            return
        for e in self.reg_fields:
            e.clear()
        self.error.hide()
        self._switch(0)
        self.logged_in.emit(user)
