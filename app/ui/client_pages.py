"""Страницы клиента: меню с корзиной, мои заказы, отзывы гостей."""
from PyQt5.QtCore import QSize, Qt, QTimer
from PyQt5.QtWidgets import (QButtonGroup, QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
                             QPushButton, QTextEdit, QVBoxLayout, QWidget)

from .. import services as S
from ..db import DbError
from . import theme as T
from .base import Page
from .widgets import (Avatar, Badge, Card, EmptyState, FormDialog, HBar, ItemTile, QtyControl,
                      ResponsiveGrid, StarRating, add_shadow, button, clear_layout, confirm, divider,
                      dispose, icon, is_alive, label, money, plural, search_box, show_error, status_badge, toast)


# ================================================================ карточка позиции меню
class MenuCard(QFrame):
    """Карточка позиции. Счётчик «в корзине» и кнопка «+» обновляются на месте, без перерисовки меню."""

    def __init__(self, item, on_add, in_cart=0):
        super().__init__()
        self.setObjectName("card")
        self.setMinimumWidth(220)
        self.setFixedHeight(318)
        self.item = item
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 14)
        lay.setSpacing(6)
        left = item["portions_left"]

        tile = ItemTile(item["icon"], item["color"], height=124)
        tile.dimmed = left is not None and left <= 0
        tl = QHBoxLayout(tile)
        tl.setContentsMargins(10, 10, 10, 10)
        if left is not None and left <= 0:
            tl.addWidget(Badge("Нет в наличии", "#FFFFFF", "rgba(30,24,20,0.55)"), 0, Qt.AlignTop)
        elif left is not None and left <= 5:
            tl.addWidget(Badge("Осталось {}".format(left), "#FFFFFF", "rgba(30,24,20,0.45)"), 0, Qt.AlignTop)
        tl.addStretch(1)
        if float(item.get("rating") or 0) > 0:
            r = Badge("★ {}".format(str(item["rating"]).replace(".", ",")), T.TEXT, "rgba(255,255,255,0.85)")
            tl.addWidget(r, 0, Qt.AlignTop)
        lay.addWidget(tile)

        body = QVBoxLayout()
        body.setContentsMargins(6, 4, 6, 0)
        body.setSpacing(3)
        name = label(item["name"])
        name.setStyleSheet("font-size: 11.5pt; font-weight: 700;")
        body.addWidget(name)
        body.addWidget(label(item["portion"] or item["category"], "small"))
        desc = label(item["description"] or "", "muted", wrap=True)
        desc.setStyleSheet("font-size: 9pt;")
        desc.setMaximumHeight(38)
        desc.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        body.addWidget(desc)
        body.addStretch(1)
        bottom = QHBoxLayout()
        bottom.addWidget(label(money(item["price"]), "price"))
        bottom.addStretch(1)
        self.badge = Badge("")
        bottom.addWidget(self.badge)
        self.add = QPushButton()
        self.add.setObjectName("roundAdd")
        self.add.setIcon(icon("fa5s.plus", "#FFFFFF"))
        self.add.setIconSize(QSize(13, 13))
        self.add.setCursor(Qt.PointingHandCursor)
        self.add.setToolTip("Добавить в заказ")
        self.add.clicked.connect(lambda: on_add(self.item))
        bottom.addWidget(self.add)
        body.addLayout(bottom)
        lay.addLayout(body, 1)
        self.set_in_cart(in_cart)

    def set_in_cart(self, qty):
        left = self.item["portions_left"]
        self.badge.setText("в корзине: {}".format(qty))
        self.badge.setVisible(qty > 0)
        self.add.setEnabled(qty < 50 and not (left is not None and left <= qty))


# ================================================================ корзина
class CartRow(QWidget):
    def __init__(self, item, qty, on_change):
        super().__init__()
        self.item = item
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        dot = QLabel()
        dot.setFixedSize(38, 38)
        dot.setAlignment(Qt.AlignCenter)
        dot.setStyleSheet("background: {}; border-radius: 10px;".format(item["color"]))
        dot.setPixmap(icon(item["icon"], "#FFFFFF").pixmap(16, 16))
        row.addWidget(dot)
        col = QVBoxLayout()
        col.setSpacing(0)
        n = label(item["name"])
        n.setStyleSheet("font-weight: 600;")
        col.addWidget(n)
        self.sum = label("", "small")
        col.addWidget(self.sum)
        row.addLayout(col, 1)
        self.qty = QtyControl(qty, 0, self._max())
        self.qty.changed.connect(lambda v: on_change(item["id"], v))
        row.addWidget(self.qty)
        self.set_qty(qty)

    def _max(self):
        left = self.item["portions_left"]
        return max(1, min(50, left if left is not None else 50))

    def set_item(self, item):
        self.item = item
        self.qty.maximum = self._max()

    def set_qty(self, qty):
        self.qty.set_value(qty)
        self.sum.setText(money(float(self.item["price"]) * qty))


class CartPanel(Card):
    def __init__(self, page):
        super().__init__(margins=(20, 20, 20, 20), spacing=12)
        self.page = page
        self.setFixedWidth(350)
        head = QHBoxLayout()
        head.addWidget(label("Ваш заказ", "sectionTitle"))
        head.addStretch(1)
        self.count = Badge("0")
        head.addWidget(self.count)
        self.lay.addLayout(head)

        self.empty = QWidget()
        el = QVBoxLayout(self.empty)
        el.setContentsMargins(0, 30, 0, 30)
        ic = QLabel()
        ic.setPixmap(icon("fa5s.shopping-bag", "#D8C9BB").pixmap(46, 46))
        ic.setAlignment(Qt.AlignCenter)
        el.addWidget(ic)
        el.addWidget(label("Корзина пуста", "sectionTitle", align=Qt.AlignCenter))
        el.addWidget(label("Добавьте напитки и десерты из меню", "muted", align=Qt.AlignCenter))
        self.lay.addWidget(self.empty)

        self.items_box = QVBoxLayout()
        self.items_box.setSpacing(10)
        self.lay.addLayout(self.items_box)
        self.rows = {}
        self.lay.addStretch(1)

        self.comment = QLineEdit()
        self.comment.setPlaceholderText("Комментарий: без сахара, с собой…")
        self.comment.setMaxLength(200)
        self.lay.addWidget(self.comment)
        self.lay.addWidget(divider())
        row = QHBoxLayout()
        row.addWidget(label("Итого", "muted"))
        row.addStretch(1)
        self.total = label(money(0), "bigNumber")
        row.addWidget(self.total)
        self.lay.addLayout(row)
        self.pay = button("Оплатить и заказать", "primary", "fa5s.credit-card", slot=page.checkout)
        self.pay.setMinimumHeight(46)
        self.lay.addWidget(self.pay)
        hint = label("Заказ передаётся бариста сразу после оплаты", "small", align=Qt.AlignCenter)
        self.lay.addWidget(hint)

    def render(self, cart, items_by_id):
        """Синхронизирует корзину: меняются только изменившиеся строки, остальное остаётся на месте."""
        for item_id in list(self.rows):
            if item_id not in cart or item_id not in items_by_id:
                row = self.rows.pop(item_id)
                self.items_box.removeWidget(row)
                dispose(row)
        total = 0
        count = 0
        for item_id, qty in cart.items():
            item = items_by_id.get(item_id)
            if not item:
                continue
            total += float(item["price"]) * qty
            count += qty
            row = self.rows.get(item_id)
            if row is None:
                row = CartRow(item, qty, self.page.set_qty)
                self.rows[item_id] = row
                self.items_box.addWidget(row)
            else:
                row.set_item(item)
                row.set_qty(qty)
        self.empty.setVisible(not self.rows)
        self.total.setText(money(total))
        self.count.setText("{} {}".format(count, plural(count, "позиция", "позиции", "позиций")))
        self.pay.setEnabled(bool(self.rows))
        self.pay.setText("Оплатить {}".format(money(total)) if self.rows else "Оплатить и заказать")


class PaymentDialog(QDialog):
    """Имитация онлайн-оплаты: заказ создаётся только после «успешной» оплаты."""

    def __init__(self, parent, total):
        super().__init__(parent)
        self.setWindowTitle("Оплата заказа")
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        self.setFixedWidth(400)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 26, 28, 24)
        lay.setSpacing(12)
        card = QFrame()
        card.setFixedHeight(150)
        card.setStyleSheet("QFrame {{ border-radius: 18px; background: qlineargradient(x1:0, y1:0, x2:1, y2:1,"
                           " stop:0 #2A1E17, stop:1 {}); }} QLabel {{ color: white; background: transparent; }}"
                           .format(T.ACCENT))
        cl = QVBoxLayout(card)
        cl.setContentsMargins(22, 18, 22, 18)
        top = QHBoxLayout()
        top.addWidget(QLabel("Рассвет Pay"))
        top.addStretch(1)
        chip = QLabel()
        chip.setPixmap(icon("fa5s.wifi", "#FFFFFF").pixmap(16, 16))
        top.addWidget(chip)
        cl.addLayout(top)
        cl.addStretch(1)
        amount = QLabel(money(total))
        amount.setStyleSheet("font-size: 22pt; font-weight: 700;")
        cl.addWidget(amount)
        cl.addWidget(QLabel("К оплате"))
        lay.addWidget(card)
        self.status = label("Приложите карту к терминалу или оплатите по QR-коду СБП.", "muted", wrap=True)
        lay.addWidget(self.status)
        btns = QHBoxLayout()
        btns.addWidget(button("Отмена", slot=self.reject))
        self.ok = button("Оплатить", "primary", "fa5s.lock", slot=self._pay)
        self.ok.setMinimumHeight(42)
        btns.addWidget(self.ok, 1)
        lay.addLayout(btns)

    def _pay(self):
        self.ok.setEnabled(False)
        self.ok.setText("Обработка платежа…")
        QTimer.singleShot(900, self.accept)


# ================================================================ страница меню
class MenuPage(Page):
    title = "Меню"
    auto_refresh_ms = 30000

    def __init__(self, db, user, parent=None):
        super().__init__(db, user, parent)
        first = user.get("first_name") or user["full_name"]
        self.header.set_subtitle("Добрый день, {}! Что будем пить сегодня?".format(first))
        self.search = self.header.add(search_box("Найти напиток или десерт…", 280))
        self.search.textChanged.connect(lambda _: self.render(keep_scroll=False))
        self.cart = {}
        self.items = []
        self.by_id = {}
        self.cards = {}
        self.category = None

        body = QHBoxLayout()
        body.setSpacing(22)
        left = QVBoxLayout()
        left.setSpacing(14)
        self.chips_row = QHBoxLayout()
        self.chips_row.setSpacing(8)
        left.addLayout(self.chips_row)
        self.grid = ResponsiveGrid(230, 16)
        holder = QWidget()
        hl = QVBoxLayout(holder)
        hl.setContentsMargins(4, 4, 12, 12)
        hl.addWidget(self.grid)
        hl.addStretch(1)
        self.menu_scroll = self.scroll(holder)
        left.addWidget(self.menu_scroll, 1)
        body.addLayout(left, 1)
        self.cart_panel = CartPanel(self)
        body.addWidget(self.cart_panel)
        self.root.addLayout(body, 1)
        self.chip_group = QButtonGroup(self)
        self.chip_group.buttonClicked.connect(self._chip_clicked)

    def refresh(self, silent=False):
        try:
            items = S.list_menu(self.db, only_available=True)
        except DbError as e:
            if not silent:
                show_error(self, str(e))
            return
        sig = items  # учитываем также изменение описания, иконки и других полей
        if sig == getattr(self, "_sig", None):
            return                       # ничего не изменилось — меню не трогаем
        cats_changed = [i["category"] for i in items] != [i["category"] for i in self.items]
        self._sig = sig
        self.items = items
        self.by_id = {i["id"]: i for i in self.items}
        self.cart = {k: v for k, v in self.cart.items() if k in self.by_id}
        if cats_changed or not self.chip_group.buttons():
            self._build_chips()
        self.render()

    def _build_chips(self):
        for b in self.chip_group.buttons():
            self.chip_group.removeButton(b)
        clear_layout(self.chips_row)
        cats = []
        for i in self.items:
            if i["category"] not in cats:
                cats.append(i["category"])
        if self.category not in cats:
            self.category = None
        for name in ["Все"] + cats:
            b = QPushButton(name)
            b.setObjectName("chip")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setChecked((self.category or "Все") == name)
            self.chip_group.addButton(b)
            self.chips_row.addWidget(b)
        self.chips_row.addStretch(1)

    def _chip_clicked(self, btn):
        self.category = None if btn.text() == "Все" else btn.text()
        self.render(keep_scroll=False)

    def render(self, keep_scroll=True):
        """Полная перестройка сетки — только при смене данных, поиска или категории."""
        bar = self.menu_scroll.verticalScrollBar()
        pos = bar.value() if keep_scroll else 0
        text = self.search.text().strip().lower()
        shown = [i for i in self.items
                 if (self.category is None or i["category"] == self.category)
                 and (not text or text in i["name"].lower() or text in (i["description"] or "").lower())]
        self.cards = {}
        if shown:
            cards = []
            for i in shown:
                c = MenuCard(i, self.add_to_cart, self.cart.get(i["id"], 0))
                add_shadow(c, blur=18, dy=3, alpha=12)
                self.cards[i["id"]] = c
                cards.append(c)
        else:
            cards = [EmptyState("fa5s.search", "Ничего не найдено", "Попробуйте изменить запрос")]
        self.grid.set_widgets(cards)
        self.cart_panel.render(self.cart, self.by_id)
        QTimer.singleShot(0, lambda: is_alive(bar) and bar.setValue(pos))

    def update_cart_view(self):
        """Обновляет только счётчики на карточках и корзину — без перерисовки меню."""
        for item_id, card in self.cards.items():
            if is_alive(card):
                card.set_in_cart(self.cart.get(item_id, 0))
        self.cart_panel.render(self.cart, self.by_id)

    def add_to_cart(self, item):
        item = self.by_id.get(item["id"])
        if item is None:
            return
        qty = self.cart.get(item["id"], 0)
        left = item["portions_left"]
        if qty >= 50 or (left is not None and qty >= left):
            toast(self, "Больше «{}» добавить нельзя".format(item["name"]), "warning")
            return
        self.cart[item["id"]] = qty + 1
        self.update_cart_view()          # корзина и счётчик на карточке меняются сразу

    def set_qty(self, item_id, qty):
        if qty <= 0:
            self.cart.pop(item_id, None)
        else:
            self.cart[item_id] = qty
        self.update_cart_view()

    def checkout(self):
        self.cart = {k: v for k, v in self.cart.items() if k in self.by_id and v > 0}
        if not self.cart:
            self.update_cart_view()
            return
        total = sum(float(self.by_id[k]["price"]) * v for k, v in self.cart.items())
        if PaymentDialog(self, total).exec_() != QDialog.Accepted:
            return
        try:
            order_id = S.create_order(self.db, self.user["id"], self.cart, self.cart_panel.comment.text())
        except DbError as e:
            show_error(self, "Оплата возвращена, заказ не оформлен.\n\n" + str(e))
            self.refresh()
            self.update_cart_view()
            return
        self.cart = {}
        self.cart_panel.comment.clear()
        self.update_cart_view()
        self.refresh()
        toast(self, "Заказ №{} оплачен и передан бариста".format(order_id))


# ================================================================ мои заказы
class OrderProgress(QWidget):
    STEPS = [("accepted", "Принят"), ("preparing", "Готовится"), ("issued", "Выдан")]

    def __init__(self, status):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 4, 0, 4)
        lay.setSpacing(6)
        order = [s for s, _ in self.STEPS]
        cur = order.index(status) if status in order else -1
        for i, (_, text) in enumerate(self.STEPS):
            done = i <= cur
            dot = QLabel()
            dot.setFixedSize(22, 22)
            dot.setAlignment(Qt.AlignCenter)
            dot.setStyleSheet("background: {}; border-radius: 11px;".format(T.SUCCESS if done else "#EDE6DE"))
            dot.setPixmap(icon("fa5s.check", "#FFFFFF" if done else "#CDBFB2").pixmap(10, 10))
            lay.addWidget(dot)
            t = label(text)
            t.setStyleSheet("font-weight: {}; color: {};".format(600 if i == cur else 400,
                                                                  T.TEXT if done else T.MUTED))
            lay.addWidget(t)
            if i < len(self.STEPS) - 1:
                line = QFrame()
                line.setFixedHeight(2)
                line.setMinimumWidth(30)
                line.setStyleSheet("background: {};".format(T.SUCCESS if i < cur else "#EDE6DE"))
                lay.addWidget(line, 1)


class ReviewDialog(FormDialog):
    def __init__(self, parent, order):
        super().__init__(parent, "Отзыв о заказе №{}".format(order["id"]),
                         "Оцените заказ — это поможет нам стать лучше", 440)
        self.stars = StarRating(0, editable=True, size=30)
        self.body.addWidget(self.stars, 0, Qt.AlignHCenter)
        self.text = QTextEdit()
        self.text.setPlaceholderText("Что понравилось, а что можно улучшить?")
        self.text.setFixedHeight(110)
        self.body.addWidget(self.text)
        self.ok_btn.setText("Отправить")

    def on_accept(self):
        if self.stars.value == 0:
            show_error(self, "Поставьте оценку от 1 до 5 звёзд")
            return
        self.accept()


class OrderCard(Card):
    def __init__(self, order, page):
        super().__init__(margins=(22, 18, 22, 18), spacing=10)
        top = QHBoxLayout()
        t = label("Заказ №{}".format(order["id"]))
        t.setStyleSheet("font-size: 13pt; font-weight: 700;")
        top.addWidget(t)
        top.addSpacing(8)
        top.addWidget(status_badge(order["status"]))
        top.addStretch(1)
        top.addWidget(label(order["created_at"].strftime("%d.%m.%Y, %H:%M"), "muted"))
        self.lay.addLayout(top)
        if order["status"] in ("accepted", "preparing", "issued"):
            self.lay.addWidget(OrderProgress(order["status"]))
        for it in order["items"]:
            row = QHBoxLayout()
            row.addWidget(label("{} × {}".format(it["quantity"], it["name"])))
            row.addStretch(1)
            row.addWidget(label(money(it["price"] * it["quantity"]), "muted"))
            self.lay.addLayout(row)
        if order["comment"]:
            c = label("Комментарий: " + order["comment"], "muted", wrap=True)
            self.lay.addWidget(c)
        self.lay.addWidget(divider())
        bottom = QHBoxLayout()
        bottom.addWidget(label("Итого: ", "muted"))
        bottom.addWidget(label(money(order["total"]), "price"))
        bottom.addStretch(1)
        if order["rating"]:
            bottom.addWidget(StarRating(order["rating"], size=14))
            bottom.addWidget(label("опубликован" if order["is_published"] else "на модерации", "small"))
        elif order["status"] == "issued":
            bottom.addWidget(button("Оставить отзыв", "primary", "fa5s.star",
                                    slot=lambda: page.leave_review(order)))
        if order["status"] == "accepted":
            bottom.addWidget(button("Отменить", "danger", "fa5s.times", slot=lambda: page.cancel(order)))
        self.lay.addLayout(bottom)


class MyOrdersPage(Page):
    title = "Мои заказы"
    subtitle = "Статусы обновляются автоматически"
    auto_refresh_ms = 7000

    def __init__(self, db, user, parent=None):
        super().__init__(db, user, parent)
        self.filter = "all"
        chips = QHBoxLayout()
        self.group = QButtonGroup(self)
        for key, text in (("all", "Все"), ("active", "Активные"), ("done", "Завершённые")):
            b = QPushButton(text)
            b.setObjectName("chip")
            b.setCheckable(True)
            b.setChecked(key == "all")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _, k=key: self._set_filter(k))
            self.group.addButton(b)
            chips.addWidget(b)
        chips.addStretch(1)
        self.root.addLayout(chips)
        w, self.list = self.vbox_widget(14)
        self.list_holder = w
        self.root.addWidget(self.scroll(w), 1)
        self._sig = None

    def _set_filter(self, key):
        self.filter = key
        self._sig = None
        self.refresh()

    def refresh(self, silent=False):
        try:
            orders = S.client_orders(self.db, self.user["id"])
        except DbError as e:
            if not silent:
                show_error(self, str(e))
            return
        if self.filter == "active":
            orders = [o for o in orders if o["status"] in ("accepted", "preparing")]
        elif self.filter == "done":
            orders = [o for o in orders if o["status"] in ("issued", "cancelled")]
        sig = [(o["id"], o["status"], o["rating"], o["is_published"]) for o in orders]
        if sig == self._sig:
            return
        if self._sig is not None and silent:
            old = dict((s[0], s[1]) for s in self._sig)
            for o in orders:
                if old.get(o["id"]) not in (None, o["status"]) and o["status"] == "issued":
                    toast(self, "Заказ №{} готов — заберите его на стойке!".format(o["id"]))
        self._sig = sig
        clear_layout(self.list)
        if not orders:
            self.list.addWidget(EmptyState("fa5s.receipt", "Заказов пока нет",
                                           "Оформите первый заказ в разделе «Меню»"))
        for o in orders:
            self.list.addWidget(OrderCard(o, self))
        self.list.addStretch(1)

    def leave_review(self, order):
        dlg = ReviewDialog(self, order)
        if dlg.exec_() == QDialog.Accepted:
            if self.run(S.add_review, self.db, order["id"], self.user["id"], dlg.stars.value,
                        dlg.text.toPlainText(), success="Спасибо за отзыв! Он появится после проверки"):
                self._sig = None
                self.refresh()

    def cancel(self, order):
        if confirm(self, "Отмена заказа", "Отменить заказ №{}? Деньги вернутся на карту.".format(order["id"]),
                   "Отменить заказ", danger=True):
            if self.run(S.cancel_own_order, self.db, order["id"], self.user["id"], success="Заказ отменён"):
                self._sig = None
                self.refresh()


# ================================================================ отзывы гостей
class ReviewCard(Card):
    def __init__(self, r, actions=None):
        super().__init__(margins=(20, 16, 20, 16), spacing=8)
        top = QHBoxLayout()
        top.setSpacing(12)
        top.addWidget(Avatar(r["client_name"], 40))
        col = QVBoxLayout()
        col.setSpacing(0)
        parts = (r["client_name"] or "Гость").split()
        name = parts[1] + " " + parts[0][0] + "." if len(parts) >= 2 else " ".join(parts)
        n = label(name)
        n.setStyleSheet("font-weight: 700;")
        col.addWidget(n)
        col.addWidget(label(r["created_at"].strftime("%d.%m.%Y"), "small"))
        top.addLayout(col)
        top.addStretch(1)
        top.addWidget(StarRating(r["rating"], size=15))
        self.lay.addLayout(top)
        if r["text"]:
            t = label(r["text"], wrap=True)
            t.setStyleSheet("font-size: 10.5pt;")
            self.lay.addWidget(t)
        if r.get("items"):
            self.lay.addWidget(label("Заказ: " + r["items"], "small", wrap=True))
        if actions:
            self.lay.addLayout(actions)


class ReviewsFeedPage(Page):
    title = "Отзывы гостей"
    subtitle = "Что говорят о нас посетители"

    def __init__(self, db, user, parent=None):
        super().__init__(db, user, parent)
        body = QHBoxLayout()
        body.setSpacing(22)
        w, self.list = self.vbox_widget(12)
        body.addWidget(self.scroll(w), 1)
        self.summary = Card(margins=(22, 22, 22, 22), spacing=10)
        self.summary.setFixedWidth(320)
        body.addWidget(self.summary, 0, Qt.AlignTop)
        self.root.addLayout(body, 1)

    def refresh(self, silent=False):
        try:
            reviews = S.list_reviews(self.db, only_published=True)
        except DbError as e:
            if not silent:
                show_error(self, str(e))
            return
        if reviews == getattr(self, "_last_reviews", None):
            return
        clear_layout(self.list)
        if not reviews:
            self.list.addWidget(EmptyState("fa5s.comments", "Отзывов пока нет"))
        for r in reviews:
            self.list.addWidget(ReviewCard(r))
        self.list.addStretch(1)

        clear_layout(self.summary.lay)
        cnt = len(reviews)
        avg = sum(r["rating"] for r in reviews) / cnt if cnt else 0
        big = label("{:.1f}".format(avg).replace(".", ","))
        big.setStyleSheet("font-size: 40pt; font-weight: 800;")
        self.summary.lay.addWidget(big, 0, Qt.AlignHCenter)
        st = StarRating(round(avg), size=20)
        self.summary.lay.addWidget(st, 0, Qt.AlignHCenter)
        self.summary.lay.addWidget(label("{} {}".format(cnt, plural(cnt, "отзыв", "отзыва", "отзывов")),
                                         "muted", align=Qt.AlignCenter))
        self.summary.lay.addSpacing(8)
        for star in range(5, 0, -1):
            n = sum(1 for r in reviews if r["rating"] == star)
            self.summary.lay.addWidget(HBar("{} ★".format(star), n, cnt or 1, str(n), "#F2B33D", 40))
        self._last_reviews = reviews
