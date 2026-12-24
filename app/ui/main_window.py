"""Главное окно: боковое меню (зависит от роли) и область страниц."""
from PyQt5.QtCore import QSize, Qt, pyqtSignal
from PyQt5.QtWidgets import (QButtonGroup, QFrame, QHBoxLayout, QLabel, QPushButton, QStackedWidget,
                             QVBoxLayout, QWidget)

from .. import services as S
from . import theme as T
from .auth_window import BRAND
from .widgets import Avatar, icon, label

# (иконка, подпись, модуль, класс)
NAV = {
    "client": [
        ("fa5s.mug-hot", "Меню", "client_pages", "MenuPage"),
        ("fa5s.receipt", "Мои заказы", "client_pages", "MyOrdersPage"),
        ("fa5s.star", "Отзывы гостей", "client_pages", "ReviewsFeedPage"),
    ],
    "cashier": [
        ("fa5s.cash-register", "Очередь заказов", "cashier_pages", "QueuePage"),
        ("fa5s.utensils", "Стоп-лист", "cashier_pages", "StopListPage"),
    ],
    "admin": [
        ("fa5s.chart-pie", "Обзор", "admin_pages", "DashboardPage"),
        ("fa5s.cash-register", "Очередь заказов", "cashier_pages", "QueuePage"),
        ("fa5s.utensils", "Меню и рецепты", "admin_pages", "MenuAdminPage"),
        ("fa5s.boxes", "Склад", "admin_pages", "ProductsPage"),
        ("fa5s.comments", "Отзывы", "admin_pages", "ReviewsAdminPage"),
        ("fa5s.users", "Пользователи", "admin_pages", "UsersPage"),
        ("fa5s.chart-line", "Отчёты", "report_pages", "ReportsPage"),
    ],
}


class MainWindow(QWidget):
    logout = pyqtSignal()

    def __init__(self, db, user):
        super().__init__()
        self.db = db
        self.user = user
        self.setObjectName("root")
        self.setWindowTitle("{} — {}".format(BRAND, S.ROLE_NAMES.get(user["role"], user["role"])))
        self.resize(1360, 840)
        self.setMinimumSize(1100, 680)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._sidebar())

        self.stack = QStackedWidget()
        content = QWidget()
        cl = QVBoxLayout(content)
        cl.setContentsMargins(32, 26, 32, 24)
        cl.addWidget(self.stack)
        root.addWidget(content, 1)

        self.pages = {}
        self.group.buttons()[0].click()

    # ------------------------------------------------------------ сайдбар
    def _sidebar(self):
        bar = QFrame()
        bar.setObjectName("sidebar")
        bar.setFixedWidth(250)
        lay = QVBoxLayout(bar)
        lay.setContentsMargins(16, 22, 16, 16)
        lay.setSpacing(4)

        brand = QHBoxLayout()
        brand.setSpacing(10)
        logo = QLabel()
        logo.setFixedSize(40, 40)
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet("background: {}; border-radius: 12px;".format(T.ACCENT))
        logo.setPixmap(icon("fa5s.coffee", "#FFFFFF").pixmap(20, 20))
        brand.addWidget(logo)
        bt = QVBoxLayout()
        bt.setSpacing(0)
        bt.addWidget(label(BRAND, "brandTitle"))
        bt.addWidget(label("кофейня", "brandSub"))
        brand.addLayout(bt, 1)
        lay.addLayout(brand)
        lay.addSpacing(26)
        lay.addWidget(label("НАВИГАЦИЯ", "navSection"))
        lay.addSpacing(6)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.nav_specs = NAV.get(self.user["role"], NAV["client"])
        for i, (ic, text, _, _) in enumerate(self.nav_specs):
            b = QPushButton("   " + text)
            b.setObjectName("navButton")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setIcon(icon(ic, T.SIDEBAR_TEXT, active_color="#FFFFFF"))
            b.setIconSize(QSize(17, 17))
            b.toggled.connect(lambda checked, btn=b, ic=ic: btn.setIcon(
                icon(ic, "#FFFFFF" if checked else T.SIDEBAR_TEXT)))
            self.group.addButton(b, i)
            lay.addWidget(b)
        self.group.buttonClicked[int].connect(self.open_page)
        lay.addStretch(1)

        box = QFrame()
        box.setObjectName("userBox")
        bl = QHBoxLayout(box)
        bl.setContentsMargins(10, 10, 8, 10)
        bl.setSpacing(10)
        bl.addWidget(Avatar(self.user["full_name"], 36))
        info = QVBoxLayout()
        info.setSpacing(0)
        short = "{} {}".format(self.user.get("first_name") or "", self.user.get("last_name") or "").strip()
        nm = label(short or self.user["full_name"], "userName")
        nm.setWordWrap(True)
        nm.setToolTip(self.user["full_name"])
        info.addWidget(nm)
        info.addWidget(label(S.ROLE_NAMES.get(self.user["role"], self.user["role"]), "userRole"))
        bl.addLayout(info, 1)
        out = QPushButton()
        out.setObjectName("logoutButton")
        out.setIcon(icon("fa5s.sign-out-alt", T.SIDEBAR_TEXT))
        out.setIconSize(QSize(16, 16))
        out.setToolTip("Выйти")
        out.setCursor(Qt.PointingHandCursor)
        out.clicked.connect(self.logout.emit)
        bl.addWidget(out)
        lay.addWidget(box)
        return bar

    # ------------------------------------------------------------ страницы
    def open_page(self, idx):
        _, _, module, cls = self.nav_specs[idx]
        key = (module, cls)
        if key not in self.pages:
            mod = __import__("app.ui." + module, fromlist=[cls])
            page = getattr(mod, cls)(self.db, self.user, parent=self.stack)
            self.pages[key] = page
            self.stack.addWidget(page)
        page = self.pages[key]
        self.stack.setCurrentWidget(page)
        if hasattr(page, "refresh"):
            page.refresh()

    def closeEvent(self, e):
        for page in self.pages.values():
            if hasattr(page, "stop"):
                page.stop()
        super().closeEvent(e)
