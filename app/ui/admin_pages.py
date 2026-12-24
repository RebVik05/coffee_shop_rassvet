"""Страницы администратора: обзор, меню и рецепты, склад, отзывы, пользователи."""
import datetime as dt
from decimal import Decimal

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QGridLayout,
                             QHBoxLayout, QLabel, QLineEdit, QProgressBar, QPushButton, QRadioButton,
                             QTextEdit, QVBoxLayout, QWidget)

from .. import services as S
from ..db import DbError
from . import theme as T
from .base import Page
from .client_pages import ReviewCard
from .widgets import (Avatar, Badge, BarChart, Card, EmptyState, FormDialog, HBar, StatCard, button,
                      clear_layout, confirm, fit_widget_columns, icon, icon_button, label, make_table, money, plural, qty_fmt,
                      search_box, show_error, table_item, toast)

CATEGORY_ICONS = [("fa5s.coffee", "Кофе"), ("fa5s.mug-hot", "Кружка"), ("fa5s.glass-martini-alt", "Коктейль"),
                  ("fa5s.leaf", "Чай"), ("fa5s.birthday-cake", "Торт"), ("fa5s.bread-slice", "Выпечка"),
                  ("fa5s.cookie", "Печенье"), ("fa5s.ice-cream", "Мороженое"), ("fa5s.lemon", "Лимонад"),
                  ("fa5s.hamburger", "Еда"), ("fa5s.cheese", "Закуски"), ("fa5s.apple-alt", "Фрукты")]
CATEGORY_COLORS = ["#B5652B", "#8E5BB5", "#4C9A6A", "#D4607A", "#D19A3A", "#4A7BD0", "#2E9C9C", "#6B4E3D"]


def actions_cell(*buttons):
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(6, 0, 6, 0)
    lay.setSpacing(2)
    for b in buttons:
        lay.addWidget(b)
    lay.addStretch(1)
    return w


def pill(text, fg, bg):
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(8, 0, 8, 0)
    lay.addWidget(Badge(text, fg, bg))
    lay.addStretch(1)
    return w


# ================================================================ обзор
class DashboardPage(Page):
    title = "Обзор"
    auto_refresh_ms = 30000

    def __init__(self, db, user, parent=None):
        super().__init__(db, user, parent)
        self.header.set_subtitle(dt.date.today().strftime("Сводка на %d.%m.%Y"))
        self.header.add(button("Обновить", None, "fa5s.sync-alt", slot=self.refresh))
        kpis = QHBoxLayout()
        kpis.setSpacing(16)
        self.k_rev = StatCard("fa5s.wallet", "Выручка за 7 дней", T.ACCENT)
        self.k_orders = StatCard("fa5s.receipt", "Заказов за 7 дней", T.INFO)
        self.k_avg = StatCard("fa5s.coins", "Средний чек", T.SUCCESS)
        self.k_rating = StatCard("fa5s.star", "Оценка гостей", "#E3A21A")
        for k in (self.k_rev, self.k_orders, self.k_avg, self.k_rating):
            kpis.addWidget(k)
        self.root.addLayout(kpis)

        grid = QGridLayout()
        grid.setSpacing(16)
        chart_card = Card()
        head = QHBoxLayout()
        head.addWidget(label("Выручка за 14 дней", "sectionTitle"))
        head.addStretch(1)
        head.addWidget(label("по выданным заказам", "small"))
        chart_card.lay.addLayout(head)
        self.chart = BarChart()
        chart_card.lay.addWidget(self.chart, 1)
        grid.addWidget(chart_card, 0, 0)

        self.top_card = Card()
        grid.addWidget(self.top_card, 0, 1)
        self.low_card = Card()
        grid.addWidget(self.low_card, 1, 0)
        self.rev_card = Card()
        grid.addWidget(self.rev_card, 1, 1)
        grid.setColumnStretch(0, 3)
        grid.setColumnStretch(1, 2)
        grid.setRowStretch(0, 3)
        grid.setRowStretch(1, 2)
        self.root.addLayout(grid, 1)

    def refresh(self, silent=False):
        try:
            k = S.dashboard(self.db)
            today = dt.date.today()
            rev = S.report_revenue(self.db, today - dt.timedelta(days=13), today)
            top = S.report_popular(self.db, today - dt.timedelta(days=29), today)[:6]
            reviews = S.list_reviews(self.db, only_new=True)[:3]
        except DbError as e:
            if not silent:
                show_error(self, str(e))
            return
        data = (k, rev, top, reviews)
        if data == getattr(self, "_last_data", None):
            return
        diff = (float(k["rev7"]) - float(k["rev_prev"])) / float(k["rev_prev"]) * 100 if k["rev_prev"] else 0
        self.k_rev.set(money(k["rev7"]), "{}{:.1f}% к прошлой неделе".format("+" if diff >= 0 else "", diff),
                       T.SUCCESS if diff >= 0 else T.DANGER)
        self.k_orders.set(k["orders7"], "≈ {:.0f} в день".format(k["orders7"] / 7))
        self.k_avg.set(money(k["avg7"]), "за последние 7 дней")
        self.k_rating.set(str(k["rating"]).replace(".", ","), "новых отзывов: {}".format(k["new_reviews"]))
        self.chart.set_data([(r["day"].strftime("%d.%m"), r["revenue"]) for r in rev])

        clear_layout(self.top_card.lay)
        self.top_card.lay.addWidget(label("Популярное за 30 дней", "sectionTitle"))
        mx = max([t["qty"] for t in top] or [1])
        palette = [T.ACCENT, "#8E5BB5", "#4C9A6A", "#D4607A", "#D19A3A", T.INFO]
        for i, t in enumerate(top):
            self.top_card.lay.addWidget(HBar(t["item_name"], t["qty"], mx, "{} шт".format(t["qty"]),
                                             palette[i % len(palette)], 130))
        self.top_card.lay.addStretch(1)

        clear_layout(self.low_card.lay)
        head = QHBoxLayout()
        head.addWidget(label("Заканчивается на складе", "sectionTitle"))
        head.addStretch(1)
        head.addWidget(Badge(str(len(k["low_stock"])), T.DANGER, T.DANGER_SOFT))
        self.low_card.lay.addLayout(head)
        if not k["low_stock"]:
            self.low_card.lay.addWidget(label("Все продукты в достатке", "muted"))
        for p in k["low_stock"][:5]:
            row = QHBoxLayout()
            ic = QLabel()
            ic.setPixmap(icon("fa5s.exclamation-triangle", T.WARNING).pixmap(14, 14))
            row.addWidget(ic)
            row.addWidget(label(p["name"]))
            row.addStretch(1)
            row.addWidget(label("{} / мин. {} {}".format(qty_fmt(p["stock"]), qty_fmt(p["min_stock"]), p["unit"]),
                                "muted"))
            self.low_card.lay.addLayout(row)
        self.low_card.lay.addStretch(1)

        clear_layout(self.rev_card.lay)
        head = QHBoxLayout()
        head.addWidget(label("Ждут модерации", "sectionTitle"))
        head.addStretch(1)
        head.addWidget(Badge(str(k["new_reviews"])))
        self.rev_card.lay.addLayout(head)
        if not reviews:
            self.rev_card.lay.addWidget(label("Новых отзывов нет", "muted"))
        for r in reviews:
            row = QHBoxLayout()
            row.addWidget(Avatar(r["client_name"], 28))
            txt = (r["text"] or "без комментария")
            t = label("{}  {}".format("★" * r["rating"], txt[:60] + ("…" if len(txt) > 60 else "")))
            t.setToolTip(txt)
            row.addWidget(t, 1)
            self.rev_card.lay.addLayout(row)
        self.rev_card.lay.addStretch(1)
        self._last_data = data


# ================================================================ меню и рецепты
class CategoriesDialog(FormDialog):
    def __init__(self, parent, db):
        super().__init__(parent, "Категории меню", "Добавляйте, переименовывайте и удаляйте категории", 520)
        self.db = db
        self.ok_btn.setText("Готово")
        self.cancel_btn.hide()
        self.table = make_table(["Категория", "Позиций", ""], stretch=0, row_height=42)
        self.table.setMinimumHeight(260)
        self.body.addWidget(self.table)
        add = QHBoxLayout()
        self.name = QLineEdit()
        self.name.setPlaceholderText("Новая категория")
        self.icon_box = QComboBox()
        for ic, title in CATEGORY_ICONS:
            self.icon_box.addItem(icon(ic, T.TEXT), title, ic)
        self.color_box = QComboBox()
        for c in CATEGORY_COLORS:
            pm_icon = icon("fa5s.circle", c)
            self.color_box.addItem(pm_icon, c, c)
        add.addWidget(self.name, 1)
        add.addWidget(self.icon_box)
        add.addWidget(self.color_box)
        add.addWidget(button("", "primary", "fa5s.plus", tooltip="Добавить", slot=self.add))
        self.body.addLayout(add)
        self.load()

    def load(self):
        try:
            cats = S.list_categories(self.db)
        except DbError as e:
            show_error(self, str(e))
            return
        self.table.setRowCount(len(cats))
        for r, c in enumerate(cats):
            it = table_item(c["name"], bold=True)
            it.setIcon(icon(c["icon"], c["color"]))
            self.table.setItem(r, 0, it)
            self.table.setItem(r, 1, table_item(c["items"], color=T.MUTED))
            self.table.setCellWidget(r, 2, actions_cell(
                icon_button("fa5s.pen", "Переименовать", lambda _, c=c: self.rename(c)),
                icon_button("fa5s.trash-alt", "Удалить", lambda _, c=c: self.delete(c), T.DANGER)))
        fit_widget_columns(self.table)

    def add(self):
        try:
            S.save_category(self.db, self.name.text(), self.icon_box.currentData(), self.color_box.currentData(),
                            self.table.rowCount() + 1)
        except DbError as e:
            show_error(self, str(e))
            return
        self.name.clear()
        self.load()

    def rename(self, c):
        dlg = FormDialog(self, "Категория «{}»".format(c["name"]))
        name = dlg.add_row("Название", QLineEdit(c["name"]))
        ib = QComboBox()
        for ic, title in CATEGORY_ICONS:
            ib.addItem(icon(ic, T.TEXT), title, ic)
        idx = ib.findData(c["icon"])
        ib.setCurrentIndex(max(idx, 0))
        dlg.add_row("Иконка", ib)
        cb = QComboBox()
        for col in CATEGORY_COLORS:
            cb.addItem(icon("fa5s.circle", col), col, col)
        idx = cb.findData(c["color"])
        if idx < 0:
            cb.addItem(icon("fa5s.circle", c["color"]), c["color"], c["color"])
            idx = cb.count() - 1
        cb.setCurrentIndex(idx)
        dlg.add_row("Цвет", cb)
        if dlg.exec_() == QDialog.Accepted:
            try:
                S.save_category(self.db, name.text(), ib.currentData(), cb.currentData(), c["sort_order"], c["id"])
            except DbError as e:
                show_error(self, str(e))
            QTimer.singleShot(0, self.load)

    def delete(self, c):
        if confirm(self, "Удаление", "Удалить категорию «{}»?".format(c["name"]), "Удалить", True):
            try:
                S.delete_category(self.db, c["id"])
            except DbError as e:
                show_error(self, str(e))
            QTimer.singleShot(0, self.load)


class MenuItemDialog(FormDialog):
    def __init__(self, parent, db, item=None):
        super().__init__(parent, "Новая позиция меню" if item is None else "Позиция «{}»".format(item["name"]),
                         "Заполните карточку и технологическую карту — по ней будут списываться продукты", 600)
        self.db = db
        self.item = item
        self.category = QComboBox()
        for c in S.list_categories(db):
            self.category.addItem(icon(c["icon"], c["color"]), c["name"], c["id"])
        self.name = QLineEdit()
        self.portion = QLineEdit()
        self.portion.setPlaceholderText("например, 300 мл или 120 г")
        self.price = QDoubleSpinBox()
        self.price.setRange(1, 100000)
        self.price.setDecimals(2)
        self.price.setSuffix(" ₽")
        self.price.setValue(200)
        self.desc = QTextEdit()
        self.desc.setFixedHeight(64)
        self.available = QCheckBox("Доступна для заказа")
        self.available.setChecked(True)
        self.add_row("Категория", self.category)
        self.add_row("Название", self.name)
        self.add_row("Порция", self.portion)
        self.add_row("Цена", self.price)
        self.add_row("Описание", self.desc)
        self.add_row("", self.available)

        self.body.addWidget(label("Технологическая карта (на одну порцию)", "sectionTitle"))
        self.recipe_table = make_table(["Продукт", "Количество", ""], stretch=0, row_height=40)
        self.recipe_table.setMinimumHeight(170)
        self.body.addWidget(self.recipe_table)
        add = QHBoxLayout()
        self.products = S.list_products(db)
        self.prod_box = QComboBox()
        for p in self.products:
            self.prod_box.addItem("{} ({})".format(p["name"], p["unit"]), p["id"])
        self.qty = QDoubleSpinBox()
        self.qty.setRange(0.001, 100000)
        self.qty.setDecimals(3)
        self.qty.setValue(10)
        add.addWidget(self.prod_box, 1)
        add.addWidget(self.qty)
        add.addWidget(button("Добавить", None, "fa5s.plus", slot=self.add_ingredient))
        self.body.addLayout(add)

        self.recipe = []      # [product_id, name, unit, qty]
        if item:
            idx = self.category.findData(item["category_id"])
            self.category.setCurrentIndex(max(idx, 0))
            self.name.setText(item["name"])
            self.portion.setText(item["portion"] or "")
            self.price.setValue(float(item["price"]))
            self.desc.setPlainText(item["description"] or "")
            self.available.setChecked(item["is_available"])
            for r in S.get_recipe(db, item["id"]):
                self.recipe.append([r["product_id"], r["name"], r["unit"], float(r["quantity"])])
        self.render_recipe()

    def render_recipe(self):
        self.recipe_table.setRowCount(len(self.recipe))
        for i, (pid, name, unit, q) in enumerate(self.recipe):
            self.recipe_table.setItem(i, 0, table_item(name, bold=True))
            self.recipe_table.setItem(i, 1, table_item("{} {}".format(qty_fmt(q), unit)))
            self.recipe_table.setCellWidget(i, 2, actions_cell(
                icon_button("fa5s.times", "Убрать", lambda _, i=i: self.remove_ingredient(i), T.DANGER)))
        fit_widget_columns(self.recipe_table)

    def add_ingredient(self):
        pid = self.prod_box.currentData()
        p = next((p for p in self.products if p["id"] == pid), None)
        if p is None:
            show_error(self, "Сначала добавьте продукты на склад")
            return
        for row in self.recipe:
            if row[0] == pid:
                row[3] = self.qty.value()
                break
        else:
            self.recipe.append([pid, p["name"], p["unit"], self.qty.value()])
        self.render_recipe()

    def remove_ingredient(self, i):
        if 0 <= i < len(self.recipe):
            del self.recipe[i]
        QTimer.singleShot(0, self.render_recipe)

    def on_accept(self):
        data = {"category_id": self.category.currentData(), "name": self.name.text(),
                "portion": self.portion.text(), "price": Decimal(str(round(self.price.value(), 2))),
                "description": self.desc.toPlainText(), "is_available": self.available.isChecked()}
        if not self.recipe and not confirm(self, "Без рецепта",
                                           "У позиции нет технологической карты — продукты не будут списываться. "
                                           "Сохранить?", "Сохранить"):
            return
        try:
            S.save_menu_item(self.db, data, [(r[0], Decimal(str(r[3]))) for r in self.recipe],
                             self.item["id"] if self.item else None)
        except DbError as e:
            show_error(self, str(e))
            return
        self.accept()


class MenuAdminPage(Page):
    title = "Меню и рецепты"
    subtitle = "Позиции меню, цены и технологические карты"

    def __init__(self, db, user, parent=None):
        super().__init__(db, user, parent)
        self.search = self.header.add(search_box("Поиск позиции…"))
        self.search.textChanged.connect(lambda _: self.render())
        self.header.add(button("Категории", None, "fa5s.tags", slot=self.edit_categories))
        self.header.add(button("Добавить позицию", "primary", "fa5s.plus", slot=lambda: self.edit(None)))
        card = Card(shadow=False, margins=(6, 6, 6, 6))
        self.table = make_table(["Позиция", "Категория", "Порция", "Цена", "Рецепт", "Порций доступно",
                                 "Статус", ""], stretch=0, row_height=52)
        self.table.doubleClicked.connect(self._double_clicked)
        card.lay.addWidget(self.table)
        self.root.addWidget(card, 1)
        self.items, self.rows = [], []

    def _double_clicked(self, idx):
        if 0 <= idx.row() < len(self.rows):
            self.edit(self.rows[idx.row()])

    def refresh(self, silent=False):
        try:
            items = S.list_menu(self.db)
            recipes = {r["menu_item_id"]: r["cnt"] for r in self.db.query(
                "SELECT menu_item_id, COUNT(*) AS cnt FROM recipes GROUP BY menu_item_id")}
        except DbError as e:
            show_error(self, str(e))
            return
        if (items, recipes) == getattr(self, "_last_data", None):
            return
        self.items, self.recipes = items, recipes
        self.render()
        self._last_data = (items, recipes)

    def render(self):
        text = self.search.text().strip().lower()
        self.rows = [i for i in self.items if not text or text in i["name"].lower()
                     or text in i["category"].lower()]
        self.table.setRowCount(len(self.rows))
        for r, it in enumerate(self.rows):
            name = table_item(it["name"], bold=True)
            name.setIcon(icon(it["icon"], it["color"]))
            self.table.setItem(r, 0, name)
            self.table.setItem(r, 1, table_item(it["category"], color=T.MUTED))
            self.table.setItem(r, 2, table_item(it["portion"] or "—", color=T.MUTED))
            self.table.setItem(r, 3, table_item(money(it["price"]), bold=True))
            n = self.recipes.get(it["id"], 0)
            self.table.setItem(r, 4, table_item("{} {}".format(n, plural(n, "продукт", "продукта", "продуктов"))
                                                if n else "нет", color=T.TEXT if n else T.DANGER))
            left = it["portions_left"]
            self.table.setItem(r, 5, table_item("∞" if left >= 999 else left, bold=True,
                                                color=T.DANGER if left <= 0 else (T.WARNING if left <= 5 else T.SUCCESS)))
            self.table.setCellWidget(r, 6, pill("В продаже", T.SUCCESS, T.SUCCESS_SOFT) if it["is_available"]
                                     else pill("Снята", T.MUTED, "#EFE9E3"))
            self.table.setCellWidget(r, 7, actions_cell(
                icon_button("fa5s.pen", "Изменить", lambda _, i=it: self.edit(i)),
                icon_button("fa5s.eye-slash" if it["is_available"] else "fa5s.eye",
                            "Снять с продажи" if it["is_available"] else "Вернуть в продажу",
                            lambda _, i=it: self.toggle(i)),
                icon_button("fa5s.trash-alt", "Удалить", lambda _, i=it: self.delete(i), T.DANGER)))
        fit_widget_columns(self.table)

    def edit(self, item):
        try:
            dlg = MenuItemDialog(self, self.db, item)
        except DbError as e:
            show_error(self, str(e))
            return
        if dlg.exec_() == QDialog.Accepted:
            toast(self, "Позиция сохранена")
            QTimer.singleShot(0, self.refresh)

    def toggle(self, item):
        if self.run(S.set_item_available, self.db, item["id"], not item["is_available"],
                    success="Позиция {}".format("снята с продажи" if item["is_available"] else "снова в продаже")):
            QTimer.singleShot(0, self.refresh)

    def delete(self, item):
        if confirm(self, "Удаление позиции", "Удалить «{}» из меню?".format(item["name"]), "Удалить", True):
            if self.run(S.delete_menu_item, self.db, item["id"], success="Позиция удалена"):
                QTimer.singleShot(0, self.refresh)

    def edit_categories(self):
        CategoriesDialog(self, self.db).exec_()
        QTimer.singleShot(0, self.refresh)


# ================================================================ склад
class ProductDialog(FormDialog):
    def __init__(self, parent, product=None):
        super().__init__(parent, "Новый продукт" if product is None else "Продукт «{}»".format(product["name"]))
        self.name = self.add_row("Название", QLineEdit(product["name"] if product else ""))
        self.unit = QComboBox()
        self.unit.addItems(S.UNITS)
        if product:
            self.unit.setCurrentText(product["unit"])
        self.add_row("Единица", self.unit)
        self.stock = QDoubleSpinBox()
        self.stock.setRange(0, 10 ** 7)
        self.stock.setDecimals(3)
        if product:
            self.stock.setValue(float(product["stock"]))
            self.stock.setEnabled(False)
            self.stock.setToolTip("Остаток меняется кнопками «Приход» и «Списание»")
        self.add_row("Остаток", self.stock)
        self.min_stock = QDoubleSpinBox()
        self.min_stock.setRange(0, 10 ** 7)
        self.min_stock.setDecimals(3)
        if product:
            self.min_stock.setValue(float(product["min_stock"]))
        self.add_row("Мин. остаток", self.min_stock)


class AdjustDialog(FormDialog):
    def __init__(self, parent, product):
        super().__init__(parent, "Движение продукта «{}»".format(product["name"]),
                         "Текущий остаток: {} {}".format(qty_fmt(product["stock"]), product["unit"]), 420)
        self.ok_btn.setText("Провести")
        row = QHBoxLayout()
        self.inc = QRadioButton("Приход (поступление)")
        self.dec = QRadioButton("Списание (порча, инвентаризация)")
        self.inc.setChecked(True)
        col = QVBoxLayout()
        col.addWidget(self.inc)
        col.addWidget(self.dec)
        row.addLayout(col)
        self.body.addLayout(row)
        self.amount = QDoubleSpinBox()
        self.amount.setRange(0.001, 10 ** 7)
        self.amount.setDecimals(3)
        self.amount.setValue(1000 if product["unit"] != "шт" else 10)
        self.amount.setSuffix(" " + product["unit"])
        self.body.addWidget(self.amount)

    def delta(self):
        v = Decimal(str(self.amount.value()))
        return v if self.inc.isChecked() else -v


class ProductsPage(Page):
    title = "Склад"
    subtitle = "Остатки продуктов; списание по заказам происходит автоматически при выдаче"

    def __init__(self, db, user, parent=None):
        super().__init__(db, user, parent)
        self.search = self.header.add(search_box("Поиск продукта…"))
        self.search.textChanged.connect(lambda _: self.refresh())
        self.header.add(button("Добавить продукт", "primary", "fa5s.plus", slot=self.add))
        card = Card(shadow=False, margins=(6, 6, 6, 6))
        self.table = make_table(["Продукт", "Остаток", "Уровень", "Мин. остаток", "В резерве", "В рецептах",
                                 "Статус", ""], stretch=0, row_height=52)
        card.lay.addWidget(self.table)
        self.root.addWidget(card, 1)

    def refresh(self, silent=False):
        try:
            rows = S.list_products(self.db, self.search.text().strip())
        except DbError as e:
            show_error(self, str(e))
            return
        if rows == getattr(self, "_last_rows", None):
            return
        self.table.setRowCount(len(rows))
        for r, p in enumerate(rows):
            stock, mn = float(p["stock"]), float(p["min_stock"])
            if stock <= 0:
                status = ("Нет в наличии", T.DANGER, T.DANGER_SOFT)
            elif stock <= mn:
                status = ("Заканчивается", T.WARNING, T.WARNING_SOFT)
            else:
                status = ("В норме", T.SUCCESS, T.SUCCESS_SOFT)
            self.table.setItem(r, 0, table_item(p["name"], bold=True))
            self.table.setItem(r, 1, table_item("{} {}".format(qty_fmt(p["stock"]), p["unit"]), bold=True))
            bar = QProgressBar()
            bar.setTextVisible(False)
            bar.setFixedSize(120, 8)
            bar.setMaximum(100)
            bar.setValue(int(min(100, stock / (mn * 4) * 100)) if mn else 100)
            bar.setStyleSheet("QProgressBar::chunk {{ background: {}; border-radius: 4px; }}".format(status[1]))
            holder = QWidget()
            hl = QHBoxLayout(holder)
            hl.setContentsMargins(10, 0, 10, 0)
            hl.addWidget(bar)
            self.table.setCellWidget(r, 2, holder)
            self.table.setItem(r, 3, table_item("{} {}".format(qty_fmt(p["min_stock"]), p["unit"]), color=T.MUTED))
            self.table.setItem(r, 4, table_item("{} {}".format(qty_fmt(p["reserved"]), p["unit"])
                                                if p["reserved"] else "—", color=T.MUTED))
            self.table.setItem(r, 5, table_item(p["used_in"], color=T.MUTED))
            self.table.setCellWidget(r, 6, pill(*status))
            self.table.setCellWidget(r, 7, actions_cell(
                icon_button("fa5s.exchange-alt", "Приход / списание", lambda _, p=p: self.adjust(p), T.ACCENT),
                icon_button("fa5s.pen", "Изменить", lambda _, p=p: self.edit(p)),
                icon_button("fa5s.trash-alt", "Удалить", lambda _, p=p: self.delete(p), T.DANGER)))
        fit_widget_columns(self.table)
        self._last_rows = rows

    def add(self):
        dlg = ProductDialog(self)
        if dlg.exec_() == QDialog.Accepted:
            if self.run(S.save_product, self.db, dlg.name.text(), dlg.unit.currentText(),
                        Decimal(str(dlg.stock.value())), Decimal(str(dlg.min_stock.value())),
                        success="Продукт добавлен"):
                QTimer.singleShot(0, self.refresh)

    def edit(self, p):
        dlg = ProductDialog(self, p)
        if dlg.exec_() == QDialog.Accepted:
            if self.run(S.save_product, self.db, dlg.name.text(), dlg.unit.currentText(), None,
                        Decimal(str(dlg.min_stock.value())), p["id"], success="Изменения сохранены"):
                QTimer.singleShot(0, self.refresh)

    def adjust(self, p):
        dlg = AdjustDialog(self, p)
        if dlg.exec_() == QDialog.Accepted:
            d = dlg.delta()
            if self.run(S.adjust_stock, self.db, p["id"], d,
                        success="{}: {}{} {}".format(p["name"], "+" if d > 0 else "", qty_fmt(d), p["unit"])):
                QTimer.singleShot(0, self.refresh)

    def delete(self, p):
        if confirm(self, "Удаление", "Удалить продукт «{}»?".format(p["name"]), "Удалить", True):
            if self.run(S.delete_product, self.db, p["id"], success="Продукт удалён"):
                QTimer.singleShot(0, self.refresh)


# ================================================================ отзывы (модерация)
class ReviewsAdminPage(Page):
    title = "Отзывы"
    subtitle = "Модерация отзывов: опубликованные видят все гости"

    def __init__(self, db, user, parent=None):
        super().__init__(db, user, parent)
        self.mode = "new"
        chips = QHBoxLayout()
        self.group = QButtonGroup(self)
        for key, text in (("new", "На модерации"), ("published", "Опубликованные"), ("all", "Все")):
            b = QPushButton(text)
            b.setObjectName("chip")
            b.setCheckable(True)
            b.setChecked(key == self.mode)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _, k=key: self._set_mode(k))
            self.group.addButton(b)
            chips.addWidget(b)
        chips.addStretch(1)
        self.summary = label("", "muted")
        chips.addWidget(self.summary)
        self.root.addLayout(chips)
        w, self.list = self.vbox_widget(12)
        self.root.addWidget(self.scroll(w), 1)

    def _set_mode(self, key):
        self.mode = key
        QTimer.singleShot(0, self.refresh)

    def refresh(self, silent=False):
        try:
            rows = S.list_reviews(self.db, only_published=self.mode == "published", only_new=self.mode == "new")
            summ = S.reviews_summary(self.db)
        except DbError as e:
            show_error(self, str(e))
            return
        if (self.mode, rows, summ) == getattr(self, "_last_data", None):
            return
        self.summary.setText("Средняя оценка опубликованных: {} ★ · {} {}".format(
            str(summ["avg"]).replace(".", ","), summ["cnt"], plural(summ["cnt"], "отзыв", "отзыва", "отзывов")))
        clear_layout(self.list)
        if not rows:
            self.list.addWidget(EmptyState("fa5s.check-double", "Всё проверено",
                                           "Новые отзывы появятся здесь после того, как гости их оставят"))
        for r in rows:
            act = QHBoxLayout()
            act.addWidget(Badge("Опубликован", T.SUCCESS, T.SUCCESS_SOFT) if r["is_published"]
                          else Badge("На модерации", T.WARNING, T.WARNING_SOFT))
            act.addWidget(label("заказ №{} · {}".format(r["order_id"], money(r["total"])), "small"))
            act.addStretch(1)
            if r["is_published"]:
                act.addWidget(button("Скрыть", None, "fa5s.eye-slash", slot=lambda _, r=r: self.publish(r, False)))
            else:
                act.addWidget(button("Опубликовать", "success", "fa5s.check", slot=lambda _, r=r: self.publish(r, True)))
            act.addWidget(button("", "danger", "fa5s.trash-alt", tooltip="Удалить", slot=lambda _, r=r: self.delete(r)))
            self.list.addWidget(ReviewCard(r, act))
        self.list.addStretch(1)
        self._last_data = (self.mode, rows, summ)

    def publish(self, r, value):
        if self.run(S.set_review_published, self.db, r["id"], value,
                    success="Отзыв опубликован" if value else "Отзыв скрыт"):
            QTimer.singleShot(0, self.refresh)

    def delete(self, r):
        if confirm(self, "Удаление отзыва", "Удалить отзыв безвозвратно?", "Удалить", True):
            if self.run(S.delete_review, self.db, r["id"], success="Отзыв удалён"):
                QTimer.singleShot(0, self.refresh)


# ================================================================ пользователи
class UserDialog(FormDialog):
    def __init__(self, parent, user=None):
        super().__init__(parent, "Новый пользователь" if user is None else "Пользователь «{}»".format(user["login"]))

        def line(key, max_len):
            e = QLineEdit((user[key] or "") if user else "")
            e.setMaxLength(max_len)
            return e
        self.last_name = self.add_row("Фамилия", line("last_name", 40))
        self.first_name = self.add_row("Имя", line("first_name", 40))
        self.middle_name = self.add_row("Отчество", line("middle_name", 40))
        self.login = self.add_row("Логин", line("login", 50))
        self.phone = self.add_row("Телефон", line("phone", 20))
        self.role = QComboBox()
        for key, name in S.ROLE_NAMES.items():
            self.role.addItem(name, key)
        if user:
            self.role.setCurrentIndex(self.role.findData(user["role"]))
        self.add_row("Роль", self.role)
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText("оставьте пустым, чтобы не менять" if user else "не менее 5 символов")
        self.add_row("Пароль", self.password)
        self.active = QCheckBox("Учётная запись активна")
        self.active.setChecked(user["is_active"] if user else True)
        self.add_row("", self.active)

    def data(self):
        return {"last_name": self.last_name.text(), "first_name": self.first_name.text(),
                "middle_name": self.middle_name.text(), "login": self.login.text(), "phone": self.phone.text(),
                "role": self.role.currentData(), "password": self.password.text(),
                "is_active": self.active.isChecked()}


class UsersPage(Page):
    title = "Пользователи"
    subtitle = "Клиенты, кассиры и администраторы"

    def __init__(self, db, user, parent=None):
        super().__init__(db, user, parent)
        self.role_filter = None
        self.search = self.header.add(search_box("Имя или логин…"))
        self.search.textChanged.connect(lambda _: self.refresh())
        self.header.add(button("Добавить", "primary", "fa5s.user-plus", slot=lambda: self.edit(None)))
        chips = QHBoxLayout()
        self.group = QButtonGroup(self)
        for key, text in ((None, "Все"), ("client", "Клиенты"), ("cashier", "Кассиры"), ("admin", "Администраторы")):
            b = QPushButton(text)
            b.setObjectName("chip")
            b.setCheckable(True)
            b.setChecked(key is None)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _, k=key: self._set_role(k))
            self.group.addButton(b)
            chips.addWidget(b)
        chips.addStretch(1)
        self.root.addLayout(chips)
        card = Card(shadow=False, margins=(6, 6, 6, 6))
        self.table = make_table(["Пользователь", "Логин", "Телефон", "Роль", "Заказов", "Статус",
                                 "Зарегистрирован", ""], stretch=0, row_height=54)
        card.lay.addWidget(self.table)
        self.root.addWidget(card, 1)

    def _set_role(self, k):
        self.role_filter = k
        QTimer.singleShot(0, self.refresh)

    def refresh(self, silent=False):
        try:
            rows = S.list_users(self.db, self.search.text().strip())
        except DbError as e:
            show_error(self, str(e))
            return
        if self.role_filter:
            rows = [r for r in rows if r["role"] == self.role_filter]
        if rows == getattr(self, "_last_rows", None):
            return
        role_colors = {"admin": (T.ACCENT, T.ACCENT_SOFT), "cashier": (T.INFO, T.INFO_SOFT),
                       "client": (T.MUTED, "#EFE9E3")}
        self.table.setRowCount(len(rows))
        for r, u in enumerate(rows):
            cell = QWidget()
            cl = QHBoxLayout(cell)
            cl.setContentsMargins(10, 0, 10, 0)
            cl.setSpacing(10)
            cl.addWidget(Avatar(u["full_name"], 32))
            nm = label(u["full_name"])
            nm.setStyleSheet("font-weight: 600;")
            cl.addWidget(nm)
            cl.addStretch(1)
            self.table.setCellWidget(r, 0, cell)
            self.table.setItem(r, 0, table_item(""))
            self.table.setItem(r, 1, table_item(u["login"]))
            self.table.setItem(r, 2, table_item(u["phone"] or "—", color=T.MUTED))
            self.table.setCellWidget(r, 3, pill(u["role_name"], *role_colors.get(u["role"], (T.MUTED, "#EFE9E3"))))
            self.table.setItem(r, 4, table_item(u["orders_count"] if u["role"] == "client" else "—"))
            self.table.setCellWidget(r, 5, pill("Активен", T.SUCCESS, T.SUCCESS_SOFT) if u["is_active"]
                                     else pill("Заблокирован", T.DANGER, T.DANGER_SOFT))
            self.table.setItem(r, 6, table_item(u["created_at"].strftime("%d.%m.%Y"), color=T.MUTED))
            self.table.setCellWidget(r, 7, actions_cell(
                icon_button("fa5s.pen", "Изменить", lambda _, u=u: self.edit(u)),
                icon_button("fa5s.trash-alt", "Удалить", lambda _, u=u: self.delete(u), T.DANGER)))
        fit_widget_columns(self.table)
        self._last_rows = rows

    def edit(self, u):
        dlg = UserDialog(self, u)
        while dlg.exec_() == QDialog.Accepted:
            data = dlg.data()
            if u and u["id"] == self.user["id"] and (data["role"] != "admin" or not data["is_active"]):
                show_error(self, "Нельзя лишить себя прав администратора или заблокировать собственную "
                                 "учётную запись")
                continue
            try:
                S.save_user(self.db, data, u["id"] if u else None)
            except DbError as e:
                show_error(self, str(e))
                continue
            toast(self, "Пользователь сохранён")
            QTimer.singleShot(0, self.refresh)
            break

    def delete(self, u):
        if u["id"] == self.user["id"]:
            show_error(self, "Нельзя удалить собственную учётную запись")
            return
        if confirm(self, "Удаление", "Удалить пользователя «{}»?".format(u["full_name"]), "Удалить", True):
            if self.run(S.delete_user, self.db, u["id"], success="Пользователь удалён"):
                QTimer.singleShot(0, self.refresh)
