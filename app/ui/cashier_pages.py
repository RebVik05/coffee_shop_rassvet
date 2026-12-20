"""Страницы кассира: очередь заказов (канбан) и стоп-лист."""
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QHeaderView, QLabel, QVBoxLayout, QWidget

from .. import services as S
from ..db import DbError
from . import theme as T
from .base import Page
from .widgets import (Badge, Card, SaleToggle, StatCard, add_shadow, button, clear_layout, confirm,
                      icon, label, make_table, money, search_box, show_error, table_item)


def age_text(sec):
    m = max(0, int(sec or 0) // 60)
    if m < 1:
        return "только что"
    if m < 60:
        return "{} мин".format(m)
    return "{} ч {} мин".format(m // 60, m % 60)


class Ticket(QFrame):
    """Карточка заказа в очереди."""

    def __init__(self, order, page):
        super().__init__()
        self.setObjectName("ticket")
        add_shadow(self, blur=14, dy=2, alpha=12)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(8)
        st = order["status"]

        top = QHBoxLayout()
        num = label("#{}".format(order["id"]))
        num.setStyleSheet("font-size: 15pt; font-weight: 800;")
        top.addWidget(num)
        top.addStretch(1)
        mins = (order["age_sec"] or 0) // 60
        late = st in ("accepted", "preparing") and mins >= 10
        clock = QLabel()
        clock.setPixmap(icon("fa5s.clock", T.DANGER if late else T.MUTED).pixmap(12, 12))
        top.addWidget(clock)
        when = order["created_at"].strftime("%H:%M")
        tm = label("{} · {}".format(when, age_text(order["age_sec"])) if st in ("accepted", "preparing")
                   else when, "small")
        if late:
            tm.setStyleSheet("color: {}; font-weight: 700; font-size: 8.5pt;".format(T.DANGER))
        top.addWidget(tm)
        lay.addLayout(top)
        lay.addWidget(label(order["client_name"], "muted"))

        for it in order["items"]:
            row = QHBoxLayout()
            q = label("{}×".format(it["quantity"]))
            q.setStyleSheet("font-weight: 800; color: {};".format(T.ACCENT))
            q.setFixedWidth(28)
            row.addWidget(q)
            n = label(it["name"])
            n.setStyleSheet("font-size: 10.5pt; font-weight: 600;")
            row.addWidget(n, 1)
            lay.addLayout(row)
        if order["comment"]:
            c = label(order["comment"], wrap=True)
            c.setStyleSheet("background: {}; color: #8A5A12; border-radius: 8px; padding: 6px 10px; "
                            "font-size: 9pt;".format(T.WARNING_SOFT))
            lay.addWidget(c)

        bottom = QHBoxLayout()
        bottom.addWidget(label(money(order["total"]), "price"))
        bottom.addStretch(1)
        if st == "accepted":
            bottom.addWidget(button("", "danger", "fa5s.times", tooltip="Отменить заказ",
                                    slot=lambda: page.change(order, "cancelled")))
            bottom.addWidget(button("Готовить", "primary", "fa5s.fire",
                                    slot=lambda: page.change(order, "preparing")))
        elif st == "preparing":
            bottom.addWidget(button("", "danger", "fa5s.times", tooltip="Отменить заказ",
                                    slot=lambda: page.change(order, "cancelled")))
            bottom.addWidget(button("Выдать", "success", "fa5s.check",
                                    slot=lambda: page.change(order, "issued")))
        else:
            b = Badge(S.STATUS_NAMES.get(st, st), *T.STATUS_COLORS.get(st, (T.MUTED, "#EEE")))
            bottom.addWidget(b)
        lay.addLayout(bottom)


class Column(QFrame):
    def __init__(self, title, color, page):
        super().__init__()
        self.setObjectName("column")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 14, 12, 12)
        lay.setSpacing(10)
        head = QHBoxLayout()
        dot = QLabel()
        dot.setFixedSize(10, 10)
        dot.setStyleSheet("background: {}; border-radius: 5px;".format(color))
        head.addWidget(dot)
        t = label(title)
        t.setStyleSheet("font-size: 11.5pt; font-weight: 700;")
        head.addWidget(t)
        head.addStretch(1)
        self.count = Badge("0", T.TEXT, "#FFFFFF")
        head.addWidget(self.count)
        lay.addLayout(head)
        w, self.list = Page.vbox_widget(10)
        self.list.setContentsMargins(2, 2, 6, 2)
        lay.addWidget(Page.scroll(w), 1)

    def fill(self, orders, page, empty_text):
        clear_layout(self.list)
        self.count.setText(str(len(orders)))
        if not orders:
            e = label(empty_text, "muted", align=Qt.AlignCenter, wrap=True)
            e.setContentsMargins(10, 30, 10, 30)
            self.list.addWidget(e)
        for o in orders:
            self.list.addWidget(Ticket(o, page))
        self.list.addStretch(1)


class QueuePage(Page):
    title = "Очередь заказов"
    subtitle = "Новые заказы появляются автоматически"
    auto_refresh_ms = 5000

    def __init__(self, db, user):
        super().__init__(db, user)
        self.header.add(button("Обновить", None, "fa5s.sync-alt", slot=lambda: self.refresh(force=True)))
        stats = QHBoxLayout()
        stats.setSpacing(16)
        self.s_queue = StatCard("fa5s.hourglass-half", "В работе", T.WARNING)
        self.s_issued = StatCard("fa5s.check-circle", "Выдано сегодня", T.SUCCESS)
        self.s_rev = StatCard("fa5s.wallet", "Выручка за сегодня", T.ACCENT)
        for s in (self.s_queue, self.s_issued, self.s_rev):
            stats.addWidget(s)
        self.root.addLayout(stats)
        board = QHBoxLayout()
        board.setSpacing(16)
        self.c_new = Column("Новые", T.INFO, self)
        self.c_prep = Column("Готовятся", T.WARNING, self)
        self.c_done = Column("Завершены сегодня", T.SUCCESS, self)
        for c in (self.c_new, self.c_prep, self.c_done):
            board.addWidget(c, 1)
        self.root.addLayout(board, 1)
        self._sig = None

    def refresh(self, silent=False, force=False):
        try:
            orders = S.queue_orders(self.db)
            stats = S.today_stats(self.db)
        except DbError as e:
            if not silent:
                show_error(self, str(e))
            return
        self.s_queue.set(stats["in_queue"], "заказов ожидают выдачи")
        self.s_issued.set(stats["issued"], "заказов за сегодня")
        self.s_rev.set(money(stats["revenue"]), "по выданным заказам")
        sig = [(o["id"], o["status"], (o["age_sec"] or 0) // 60) for o in orders]
        if sig == self._sig and not force:
            return
        self._sig = sig
        self.c_new.fill([o for o in orders if o["status"] == "accepted"], self, "Новых заказов нет")
        self.c_prep.fill([o for o in orders if o["status"] == "preparing"], self, "Сейчас ничего не готовится")
        done = [o for o in orders if o["status"] in ("issued", "cancelled")]
        done.sort(key=lambda o: o["issued_at"] or o["created_at"], reverse=True)
        self.c_done.fill(done[:30], self, "Сегодня ещё не было выданных заказов")

    def change(self, order, status):
        if status == "cancelled" and not confirm(
                self, "Отмена заказа", "Отменить заказ №{}? Клиенту будет возвращена оплата.".format(order["id"]),
                "Отменить заказ", danger=True):
            return
        msg = {"preparing": "Заказ №{} передан в приготовление", "issued": "Заказ №{} выдан",
               "cancelled": "Заказ №{} отменён"}[status].format(order["id"])
        if self.run(S.set_order_status, self.db, order["id"], status, self.user["id"], success=msg):
            self.refresh(force=True)


class StopListPage(Page):
    title = "Стоп-лист"
    subtitle = "Нажмите на переключатель, чтобы поставить позицию в стоп-лист или вернуть в продажу"
    auto_refresh_ms = 30000

    def __init__(self, db, user):
        super().__init__(db, user)
        self.search = self.header.add(search_box("Поиск позиции…"))
        self.search.textChanged.connect(lambda _: self.render())
        card = Card(shadow=False, margins=(6, 6, 6, 6))
        self.table = make_table(["Позиция", "Категория", "Цена", "Можно приготовить", "Статус"],
                                stretch=0, row_height=50)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(4, QHeaderView.Fixed)
        self.table.setColumnWidth(4, 200)
        card.lay.addWidget(self.table)
        self.root.addWidget(card, 1)
        self.items = []
        self._sig = None

    def refresh(self, silent=False):
        try:
            items = S.list_menu(self.db)
        except DbError as e:
            if not silent:
                show_error(self, str(e))
            return
        sig = [(i["id"], i["is_available"], i["portions_left"], i["price"], i["name"]) for i in items]
        if silent and sig == self._sig:
            return
        self._sig = sig
        self.items = items
        self.render()

    def render(self):
        text = self.search.text().strip().lower()
        rows = [i for i in self.items if not text or text in i["name"].lower() or text in i["category"].lower()]
        self.table.setRowCount(len(rows))
        for r, it in enumerate(rows):
            self.table.setItem(r, 0, table_item(it["name"], bold=True,
                                                color=T.TEXT if it["is_available"] else T.MUTED))
            self.table.setItem(r, 1, table_item(it["category"], color=T.MUTED))
            self.table.setItem(r, 2, table_item(money(it["price"])))
            left = it["portions_left"] if it["portions_left"] is not None else 999
            color = T.DANGER if left <= 0 else (T.WARNING if left <= 5 else T.SUCCESS)
            self.table.setItem(r, 3, table_item("{} порц.".format(max(left, 0)) if left < 999 else "без ограничений",
                                                color=color, bold=True))
            box = QWidget()
            bl = QHBoxLayout(box)
            bl.setContentsMargins(10, 0, 10, 0)
            sw = SaleToggle(it["is_available"])
            sw.clicked.connect(lambda v, i=it: self.toggle(i, v))
            bl.addWidget(sw)
            bl.addStretch(1)
            self.table.setCellWidget(r, 4, box)

    def toggle(self, item, value):
        if self.run(S.set_item_available, self.db, item["id"], value,
                    success="«{}» {}".format(item["name"], "снова в продаже" if value else "добавлен в стоп-лист")):
            item["is_available"] = value
        self._sig = None
        QTimer.singleShot(0, self.refresh)
