"""Отчёты за период с экспортом в PDF."""
import datetime as dt
import html
import os

from PyQt5.QtCore import QDate, QMarginsF, Qt
from PyQt5.QtGui import QPageLayout, QPageSize, QTextDocument
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtWidgets import (QButtonGroup, QFileDialog, QHBoxLayout, QPushButton,
                             QStackedWidget, QVBoxLayout, QWidget)

from .. import services as S
from ..db import DbError
from . import theme as T
from .base import Page
from .widgets import (BarChart, CalendarDateField, Card, HBar, StarRating, StatCard, button, clear_layout, label, make_table,
                      money, plural, qty_fmt, show_error, table_item, toast)

TABS = [("revenue", "Выручка"), ("popular", "Популярные позиции"),
        ("stock", "Расход продуктов"), ("reviews", "Отзывы")]


class ReportsPage(Page):
    title = "Отчёты"
    subtitle = "Аналитика за выбранный период"

    def __init__(self, db, user, parent=None):
        super().__init__(db, user, parent)
        today = QDate.currentDate()
        self.d_from = CalendarDateField(today.addDays(-29))
        self.d_to = CalendarDateField(today)
        self._sync_date_limits()
        for d in (self.d_from, self.d_to):
            d.setFixedWidth(140)
            d.dateChanged.connect(self._period_changed)
        self.header.add(label("с", "muted"))
        self.header.add(self.d_from)
        self.header.add(label("по", "muted"))
        self.header.add(self.d_to)
        for days, text in ((7, "7 дней"), (30, "30 дней"), (90, "90 дней")):
            b = QPushButton(text)
            b.setObjectName("chip")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _, d=days: self.quick(d))
            self.header.add(b)
        self.header.add(button("Экспорт в PDF", "primary", "fa5s.file-pdf", slot=self.export_pdf))

        tabs = QHBoxLayout()
        self.tab_group = QButtonGroup(self)
        self.stack = QStackedWidget()
        self.pages = {}
        for i, (key, text) in enumerate(TABS):
            b = QPushButton(text)
            b.setObjectName("tab")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            self.tab_group.addButton(b, i)
            tabs.addWidget(b)
            w = QWidget()
            lay = QVBoxLayout(w)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(16)
            self.pages[key] = lay
            self.stack.addWidget(w)
        tabs.addStretch(1)
        self.tab_group.buttonClicked[int].connect(self.stack.setCurrentIndex)
        self.tab_group.button(0).setChecked(True)
        self.root.addLayout(tabs)
        self.root.addWidget(self.stack, 1)
        self.data = {}

    def _sync_date_limits(self):
        # Начальная дата не позже конечной, конечная не позже сегодня.
        self.d_to.setMaximumDate(QDate.currentDate())
        self.d_from.setMaximumDate(self.d_to.date())
        self.d_to.setMinimumDate(self.d_from.date())

    def _period_changed(self, _date):
        self._sync_date_limits()
        self.refresh()

    def quick(self, days):
        # Сначала расширяем допустимый диапазон до сегодняшнего дня.
        # Иначе прежняя конечная дата может помешать выбрать новый период.
        today = QDate.currentDate()
        for field in (self.d_from, self.d_to):
            field.blockSignals(True)
        try:
            self.d_to.setMaximumDate(today)
            self.d_to.setDate(today)
            self.d_from.setMaximumDate(today)
            self.d_from.setDate(today.addDays(-(days - 1)))
            self._sync_date_limits()
        finally:
            for field in (self.d_from, self.d_to):
                field.blockSignals(False)
        self.refresh()

    def period(self):
        return self.d_from.date().toPyDate(), self.d_to.date().toPyDate()

    def refresh(self, silent=False):
        d1, d2 = self.period()
        try:
            data = {"revenue": S.report_revenue(self.db, d1, d2),
                         "popular": S.report_popular(self.db, d1, d2),
                         "stock": S.report_consumption(self.db, d1, d2),
                         "reviews": S.report_reviews(self.db, d1, d2)}
        except DbError as e:
            show_error(self, str(e))
            return
        previous = self.data
        self.data = data
        for key, render in (("revenue", self._revenue), ("popular", self._popular),
                            ("stock", self._stock), ("reviews", self._reviews)):
            if key not in previous or previous[key] != data[key]:
                render()

    # ------------------------------------------------------------ вкладки
    def _revenue(self):
        lay = self.pages["revenue"]
        clear_layout(lay)
        rows = self.data["revenue"]
        total = sum(r["revenue"] for r in rows)
        orders = sum(r["orders_count"] for r in rows)
        kp = QHBoxLayout()
        kp.setSpacing(16)
        for ic, title, value, color in (("fa5s.wallet", "Выручка", money(total), T.ACCENT),
                                        ("fa5s.receipt", "Выданных заказов", orders, T.INFO),
                                        ("fa5s.coins", "Средний чек", money(total / orders if orders else 0), T.SUCCESS),
                                        ("fa5s.calendar-alt", "В среднем за день", money(total / len(rows) if rows else 0),
                                         "#8E5BB5")):
            c = StatCard(ic, title, color)
            c.set(value)
            kp.addWidget(c)
        lay.addLayout(kp)
        body = QHBoxLayout()
        body.setSpacing(16)
        chart_card = Card()
        chart_card.lay.addWidget(label("Выручка по дням", "sectionTitle"))
        chart = BarChart()
        chart.set_data([(r["day"].strftime("%d.%m"), r["revenue"]) for r in rows])
        chart_card.lay.addWidget(chart, 1)
        body.addWidget(chart_card, 3)
        tcard = Card(shadow=False, margins=(6, 12, 6, 6))
        t = make_table(["Дата", "Заказов", "Выручка", "Ср. чек"], stretch=0, row_height=36)
        t.setRowCount(len(rows))
        for i, r in enumerate(reversed(rows)):
            t.setItem(i, 0, table_item(r["day"].strftime("%d.%m.%Y")))
            t.setItem(i, 1, table_item(r["orders_count"]))
            t.setItem(i, 2, table_item(money(r["revenue"]), bold=True))
            t.setItem(i, 3, table_item(money(r["avg_check"]), color=T.MUTED))
        tcard.lay.addWidget(t)
        body.addWidget(tcard, 2)
        lay.addLayout(body, 1)

    def _popular(self):
        lay = self.pages["popular"]
        clear_layout(lay)
        rows = self.data["popular"]
        body = QHBoxLayout()
        body.setSpacing(16)
        bars = Card()
        bars.lay.addWidget(label("Топ-10 по количеству порций", "sectionTitle"))
        mx = max([r["qty"] for r in rows] or [1])
        palette = [T.ACCENT, "#8E5BB5", "#4C9A6A", "#D4607A", "#D19A3A", T.INFO]
        for i, r in enumerate(rows[:10]):
            bars.lay.addWidget(HBar(r["item_name"], r["qty"], mx, "{} шт".format(r["qty"]),
                                    palette[i % len(palette)], 150))
        if not rows:
            bars.lay.addWidget(label("Нет продаж за период", "muted"))
        bars.lay.addStretch(1)
        body.addWidget(bars, 2)
        tcard = Card(shadow=False, margins=(6, 12, 6, 6))
        t = make_table(["Позиция", "Категория", "Продано", "Выручка", "Доля"], stretch=0, row_height=38)
        total = sum(r["revenue"] for r in rows) or 1
        t.setRowCount(len(rows))
        for i, r in enumerate(rows):
            t.setItem(i, 0, table_item(r["item_name"], bold=True))
            t.setItem(i, 1, table_item(r["category"], color=T.MUTED))
            t.setItem(i, 2, table_item("{} шт".format(r["qty"])))
            t.setItem(i, 3, table_item(money(r["revenue"]), bold=True))
            t.setItem(i, 4, table_item("{:.1f}%".format(float(r["revenue"]) / float(total) * 100), color=T.MUTED))
        tcard.lay.addWidget(t)
        body.addWidget(tcard, 3)
        lay.addLayout(body, 1)

    def _stock(self):
        lay = self.pages["stock"]
        clear_layout(lay)
        rows = self.data["stock"]
        low = [r for r in rows if r["stock"] <= r["min_stock"]]
        info = label("Расход рассчитан по технологическим картам выданных заказов. "
                     "Ниже минимального остатка: {} {}.".format(len(low), plural(len(low), "продукт", "продукта",
                                                                                 "продуктов")), "muted")
        lay.addWidget(info)
        tcard = Card(shadow=False, margins=(6, 12, 6, 6))
        t = make_table(["Продукт", "Израсходовано", "Остаток", "Мин. остаток"],
                       stretch=0, row_height=40)
        t.setRowCount(len(rows))
        for i, r in enumerate(rows):
            t.setItem(i, 0, table_item(r["product"], bold=True))
            t.setItem(i, 1, table_item("{} {}".format(qty_fmt(r["used"]), r["unit"])))
            t.setItem(i, 2, table_item("{} {}".format(qty_fmt(r["stock"]), r["unit"]), bold=True,
                                       color=T.DANGER if r["stock"] <= r["min_stock"] else T.TEXT))
            t.setItem(i, 3, table_item("{} {}".format(qty_fmt(r["min_stock"]), r["unit"]), color=T.MUTED))
        tcard.lay.addWidget(t)
        lay.addWidget(tcard, 1)

    def _reviews(self):
        lay = self.pages["reviews"]
        clear_layout(lay)
        rows = self.data["reviews"]
        cnt = sum(r["reviews_count"] for r in rows)
        avg = sum(r["rating"] * r["reviews_count"] for r in rows) / cnt if cnt else 0
        body = QHBoxLayout()
        body.setSpacing(16)
        left = Card(margins=(26, 26, 26, 26))
        left.setFixedWidth(300)
        big = label("{:.2f}".format(avg).replace(".", ","))
        big.setStyleSheet("font-size: 42pt; font-weight: 800;")
        left.lay.addWidget(big, 0, Qt.AlignHCenter)
        left.lay.addWidget(StarRating(round(avg), size=22), 0, Qt.AlignHCenter)
        left.lay.addWidget(label("{} {} за период".format(cnt, plural(cnt, "отзыв", "отзыва", "отзывов")),
                                 "muted", align=Qt.AlignCenter))
        left.lay.addStretch(1)
        body.addWidget(left)
        right = Card()
        right.lay.addWidget(label("Распределение оценок", "sectionTitle"))
        colors = {5: T.SUCCESS, 4: "#7DB65A", 3: "#E3A21A", 2: "#E07A3A", 1: T.DANGER}
        for r in rows:
            share = r["reviews_count"] / cnt * 100 if cnt else 0
            right.lay.addWidget(HBar("{} ★".format(r["rating"]), r["reviews_count"], cnt or 1,
                                     "{} · {:.0f}%".format(r["reviews_count"], share), colors[r["rating"]], 50))
        right.lay.addStretch(1)
        body.addWidget(right, 1)
        lay.addLayout(body)
        lay.addStretch(1)

    # ------------------------------------------------------------ экспорт
    def export_pdf(self):
        if not self.data:
            return
        d1, d2 = self.period()
        default = os.path.join(os.path.expanduser("~"), "Documents",
                               "Отчёт_кофейня_{}_{}.pdf".format(d1.strftime("%d.%m"), d2.strftime("%d.%m.%Y")))
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить отчёт", default, "PDF (*.pdf)")
        if not path:
            return
        doc = QTextDocument()
        doc.setHtml(self._html(d1, d2))
        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(path)
        printer.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait,
                                          QMarginsF(15, 15, 15, 15), QPageLayout.Millimeter))
        doc.print_(printer)
        toast(self, "Отчёт сохранён: {}".format(os.path.basename(path)))

    def _html(self, d1, d2):
        e = html.escape
        css = ("body{font-family:'Segoe UI',Arial;font-size:10pt;color:#2A211C;}"
               "h1{font-size:18pt;margin:0;} h2{font-size:13pt;color:#B4692F;margin-top:18px;}"
               "table{border-collapse:collapse;width:100%;} th{background:#F6E7DA;text-align:left;padding:5px;}"
               "td{padding:4px 5px;border-bottom:1px solid #EAE1D7;} .muted{color:#8C7F75;}")
        out = ["<html><head><style>{}</style></head><body>".format(css),
               "<h1>Кофейня «Рассвет» — отчёт</h1>",
               "<p class='muted'>Период: {} — {}. Сформирован {}.</p>".format(
                   d1.strftime("%d.%m.%Y"), d2.strftime("%d.%m.%Y"), dt.datetime.now().strftime("%d.%m.%Y %H:%M"))]

        def table(headers, rows):
            out.append("<table><tr>{}</tr>".format("".join("<th>{}</th>".format(h) for h in headers)))
            for r in rows:
                out.append("<tr>{}</tr>".format("".join("<td>{}</td>".format(e(str(c))) for c in r)))
            out.append("</table>")

        rev = self.data["revenue"]
        total = sum(r["revenue"] for r in rev)
        orders = sum(r["orders_count"] for r in rev)
        out.append("<h2>1. Выручка</h2><p>Итого: <b>{}</b>, выданных заказов: <b>{}</b>, средний чек: <b>{}</b></p>"
                   .format(money(total), orders, money(total / orders if orders else 0)))
        table(["Дата", "Заказов", "Выручка", "Средний чек"],
              [(r["day"].strftime("%d.%m.%Y"), r["orders_count"], money(r["revenue"]), money(r["avg_check"]))
               for r in rev])
        out.append("<h2>2. Популярные позиции меню</h2>")
        table(["Позиция", "Категория", "Продано, шт", "Выручка"],
              [(r["item_name"], r["category"], r["qty"], money(r["revenue"])) for r in self.data["popular"]])
        out.append("<h2>3. Расход и остатки продуктов</h2>")
        table(["Продукт", "Израсходовано", "Остаток", "Мин. остаток"],
              [(r["product"], "{} {}".format(qty_fmt(r["used"]), r["unit"]),
                "{} {}".format(qty_fmt(r["stock"]), r["unit"]), "{} {}".format(qty_fmt(r["min_stock"]), r["unit"]))
               for r in self.data["stock"]])
        rv = self.data["reviews"]
        cnt = sum(r["reviews_count"] for r in rv)
        avg = sum(r["rating"] * r["reviews_count"] for r in rv) / cnt if cnt else 0
        out.append("<h2>4. Отзывы гостей</h2><p>Отзывов: <b>{}</b>, средняя оценка: <b>{:.2f}</b></p>"
                   .format(cnt, avg))
        table(["Оценка", "Количество"], [("★" * r["rating"], r["reviews_count"]) for r in rv])
        out.append("</body></html>")
        return "".join(out)
