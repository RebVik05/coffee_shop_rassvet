"""Переиспользуемые элементы интерфейса."""
from decimal import Decimal

from PyQt5.QtCore import (QDate, QEasingCurve, QPropertyAnimation, QRectF, QSize, Qt,
                          QTimer, pyqtSignal)
from PyQt5.QtGui import (QBrush, QColor, QFont, QFontMetrics, QIcon, QLinearGradient, QPainter, QPainterPath,
                         QPen)
from PyQt5.QtWidgets import (QAbstractItemView, QCalendarWidget, QDialog, QFormLayout, QFrame,
                             QGraphicsDropShadowEffect, QGraphicsOpacityEffect, QGridLayout,
                             QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMenu, QMessageBox, QProgressBar,
                             QPushButton, QSizePolicy, QTableWidget, QTableWidgetItem, QToolTip,
                             QVBoxLayout, QWidget, QWidgetAction)

from . import theme as T

try:
    from PyQt5 import sip
except ImportError:  # старые сборки PyQt5
    import sip

try:
    import qtawesome as qta
except Exception:  # библиотека иконок необязательна
    qta = None


# ================================================================ утилиты
def icon(name, color=T.TEXT, active_color=None):
    if qta is None or not name:
        return QIcon()
    try:
        if active_color:
            return qta.icon(name, color=color, color_active=active_color)
        return qta.icon(name, color=color)
    except Exception:
        return QIcon()


def money(value):
    v = Decimal(value or 0)
    if v == v.to_integral_value():
        s = "{:,.0f}".format(v)
    else:
        s = "{:,.2f}".format(v)
    return s.replace(",", " ").replace(".", ",") + " ₽"


def qty_fmt(value):
    v = Decimal(value or 0).normalize()
    s = "{:f}".format(v)
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    try:
        whole = int(Decimal(s))
        if Decimal(s) == whole:
            return "{:,}".format(whole).replace(",", " ")
    except Exception:
        pass
    return s.replace(".", ",")


def plural(n, one, few, many):
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def add_shadow(widget, blur=28, dy=6, alpha=22):
    eff = QGraphicsDropShadowEffect(widget)
    eff.setBlurRadius(blur)
    eff.setOffset(0, dy)
    eff.setColor(QColor(60, 35, 15, alpha))
    widget.setGraphicsEffect(eff)
    return eff


def is_alive(obj):
    """True, если C++-объект виджета ещё существует."""
    try:
        return obj is not None and not sip.isdeleted(obj)
    except Exception:
        return False


def dispose(widget):
    """Безопасно убирает виджет: прячет сразу, а удаляет, когда Qt закончит обработку событий.

    Немедленное удаление (setParent(None)) приводило к аварийному завершению программы,
    если виджет удалялся прямо из обработчика нажатия его же кнопки.
    """
    if is_alive(widget):
        widget.hide()
        widget.deleteLater()


def clear_layout(layout):
    if not is_alive(layout):
        return
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            dispose(w)
        elif item.layout() is not None:
            clear_layout(item.layout())
            item.layout().deleteLater()


def label(text="", obj=None, wrap=False, align=None):
    lbl = QLabel(text)
    if obj:
        lbl.setObjectName(obj)
    if wrap:
        lbl.setWordWrap(True)
    if align is not None:
        lbl.setAlignment(align)
    return lbl


def button(text="", kind=None, icon_name=None, icon_color=None, tooltip=None, slot=None):
    btn = QPushButton(text)
    if kind:
        btn.setObjectName(kind)
    if icon_name:
        if icon_color is None:
            icon_color = "#FFFFFF" if kind in ("primary", "success", "roundAdd") else (
                T.DANGER if kind == "danger" else T.TEXT)
        btn.setIcon(icon(icon_name, icon_color))
        btn.setIconSize(QSize(15, 15))
    if tooltip:
        btn.setToolTip(tooltip)
    if slot:
        btn.clicked.connect(slot)
    btn.setCursor(Qt.PointingHandCursor)
    return btn


def icon_button(icon_name, tooltip, slot=None, color=T.MUTED, size=16):
    btn = QPushButton()
    btn.setObjectName("iconButton")
    btn.setIcon(icon(icon_name, color))
    btn.setIconSize(QSize(size, size))
    btn.setToolTip(tooltip)
    btn.setCursor(Qt.PointingHandCursor)
    if slot:
        btn.clicked.connect(slot)
    return btn


def divider():
    line = QFrame()
    line.setObjectName("divider")
    line.setFrameShape(QFrame.NoFrame)
    return line


# ================================================================ карточки
class Card(QFrame):
    def __init__(self, parent=None, shadow=True, obj="card", margins=(20, 18, 20, 18), spacing=10):
        super().__init__(parent)
        self.setObjectName(obj)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(*margins)
        self.lay.setSpacing(spacing)
        if shadow:
            add_shadow(self, blur=24, dy=4, alpha=14)


class PageHeader(QWidget):
    def __init__(self, title, subtitle="", parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        box = QVBoxLayout()
        box.setSpacing(2)
        self.title = label(title, "pageTitle")
        box.addWidget(self.title)
        # Дочерний виджет с самого начала: setVisible(True) без родителя
        # открывает отдельное окно на Windows.
        self.subtitle = QLabel(subtitle, self)
        self.subtitle.setObjectName("pageSubtitle")
        box.addWidget(self.subtitle)
        lay.addLayout(box)
        self.subtitle.setVisible(bool(subtitle))
        lay.addStretch(1)
        self.right = QHBoxLayout()
        self.right.setSpacing(8)
        lay.addLayout(self.right)

    def add(self, widget):
        self.right.addWidget(widget)
        return widget

    def set_subtitle(self, text):
        self.subtitle.setText(text)
        self.subtitle.setVisible(bool(text))


class IconCircle(QLabel):
    """Круглая подложка с иконкой (для KPI и пустых состояний)."""

    def __init__(self, icon_name, color, size=44, icon_size=20, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        soft = QColor(color)
        soft.setAlpha(34)
        self.setStyleSheet("background: rgba({},{},{},{}); border-radius: {}px;".format(
            soft.red(), soft.green(), soft.blue(), soft.alpha(), size // 2))
        self.setAlignment(Qt.AlignCenter)
        self.setPixmap(icon(icon_name, color).pixmap(icon_size, icon_size))


class StatCard(Card):
    def __init__(self, icon_name, title, color=T.ACCENT, parent=None):
        super().__init__(parent, margins=(18, 16, 18, 16), spacing=6)
        top = QHBoxLayout()
        top.setSpacing(12)
        top.addWidget(IconCircle(icon_name, color))
        box = QVBoxLayout()
        box.setSpacing(0)
        t = label(title, "muted")
        box.addWidget(t)
        self.value = label("—", "bigNumber")
        box.addWidget(self.value)
        top.addLayout(box, 1)
        self.lay.addLayout(top)
        self.sub = label("", "small")
        self.lay.addWidget(self.sub)
        self.setMinimumWidth(200)

    def set(self, value, sub="", sub_color=None):
        self.value.setText(str(value))
        self.sub.setText(sub)
        if sub_color:
            self.sub.setStyleSheet("color: {}; font-weight: 600;".format(sub_color))
        else:
            self.sub.setStyleSheet("")


class Badge(QLabel):
    def __init__(self, text, fg=T.ACCENT, bg=T.ACCENT_SOFT, parent=None):
        super().__init__(text, parent)
        self.set_colors(fg, bg)
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        self._fit()

    def setText(self, text):
        super().setText(text)
        self._fit()

    def _fit(self):
        # ширина считается по жирному шрифту бейджа: иначе Qt иногда берёт обычный шрифт
        # родителя, и текст («Активен», «В продаже») обрезается
        f = T.font(8.5, QFont.Bold)
        self.setMinimumWidth(QFontMetrics(f).horizontalAdvance(self.text()) + 24)

    def set_colors(self, fg, bg):
        self.setStyleSheet("color: {}; background: {}; border-radius: 10px; padding: 3px 10px; "
                           "font-size: 8.5pt; font-weight: 700;".format(fg, bg))


def status_badge(status):
    from ..services import STATUS_NAMES
    fg, bg = T.STATUS_COLORS.get(status, (T.MUTED, "#EEE"))
    return Badge(STATUS_NAMES.get(status, status), fg, bg)


class Avatar(QWidget):
    """Кружок с инициалами."""

    COLORS = ["#C8793B", "#8E5BB5", "#4C9A6A", "#D4607A", "#4A7BD0", "#D19A3A"]

    def __init__(self, name, size=38, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        parts = [p for p in (name or "?").split() if p]
        if len(parts) >= 2:
            self.initials = (parts[1][0] + parts[0][0]).upper() if len(parts) == 3 else (
                parts[0][0] + parts[1][0]).upper()
        else:
            self.initials = (name or "?")[:2].upper()
        self.color = QColor(self.COLORS[sum(map(ord, name or "?")) % len(self.COLORS)])

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(self.color)
        p.drawEllipse(self.rect())
        p.setPen(QColor("#FFFFFF"))
        f = T.font(self.width() / 3.6, QFont.Bold)
        p.setFont(f)
        p.drawText(self.rect(), Qt.AlignCenter, self.initials)


class ItemTile(QWidget):
    """«Фото» позиции меню: градиентная плитка с иконкой категории."""

    def __init__(self, icon_name, color, height=118, radius=14, parent=None):
        super().__init__(parent)
        self.icon_name = icon_name
        self.color = QColor(color)
        self.radius = radius
        self.setMinimumHeight(height)
        self.setMaximumHeight(height)
        self.dimmed = False

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        path = QPainterPath()
        path.addRoundedRect(r, self.radius, self.radius)
        grad = QLinearGradient(r.topLeft(), r.bottomRight())
        c1 = QColor(self.color).lighter(135)
        c2 = QColor(self.color)
        if self.dimmed:
            c1, c2 = QColor("#E4DDD6"), QColor("#CFC6BD")
        grad.setColorAt(0, c1)
        grad.setColorAt(1, c2)
        p.fillPath(path, QBrush(grad))
        # декоративные круги
        p.setClipPath(path)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 28))
        p.drawEllipse(QRectF(r.width() * 0.62, -r.height() * 0.35, r.height() * 1.1, r.height() * 1.1))
        p.setBrush(QColor(255, 255, 255, 18))
        p.drawEllipse(QRectF(-r.height() * 0.3, r.height() * 0.55, r.height() * 0.8, r.height() * 0.8))
        size = int(min(r.height() * 0.46, 56))
        pm = icon(self.icon_name, "#FFFFFF").pixmap(size, size)
        p.setOpacity(0.95)
        p.drawPixmap(int(r.center().x() - size / 2), int(r.center().y() - size / 2), pm)


class StarRating(QWidget):
    changed = pyqtSignal(int)

    def __init__(self, value=0, editable=False, size=16, parent=None):
        super().__init__(parent)
        self.value = value
        self.editable = editable
        self.star = size
        self.hover = 0
        self.setFixedSize(size * 5 + 4 * 4, size + 2)
        if editable:
            self.setCursor(Qt.PointingHandCursor)
            self.setMouseTracking(True)

    def set_value(self, v):
        self.value = int(v or 0)
        self.update()

    def _index(self, x):
        return max(1, min(5, int(x // (self.star + 4)) + 1))

    def mouseMoveEvent(self, e):
        if self.editable:
            self.hover = self._index(e.x())
            self.update()

    def leaveEvent(self, _):
        self.hover = 0
        self.update()

    def mousePressEvent(self, e):
        if self.editable:
            self.value = self._index(e.x())
            self.changed.emit(self.value)
            self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        shown = self.hover or self.value
        on = icon("fa5s.star", "#F2B33D").pixmap(self.star, self.star)
        off = icon("fa5s.star", "#E6DDD3").pixmap(self.star, self.star)
        for i in range(5):
            p.drawPixmap(i * (self.star + 4), 1, on if i < shown else off)


class QtyControl(QWidget):
    changed = pyqtSignal(int)

    def __init__(self, value=1, minimum=0, maximum=50, parent=None):
        super().__init__(parent)
        self.value, self.minimum, self.maximum = value, minimum, maximum
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.minus = QPushButton()
        self.minus.setObjectName("qtyButton")
        self.minus.setIcon(icon("fa5s.minus", T.TEXT))
        self.minus.setIconSize(QSize(9, 9))
        self.minus.setCursor(Qt.PointingHandCursor)
        self.plus = QPushButton()
        self.plus.setObjectName("qtyButton")
        self.plus.setIcon(icon("fa5s.plus", T.TEXT))
        self.plus.setIconSize(QSize(9, 9))
        self.plus.setCursor(Qt.PointingHandCursor)
        self.lbl = QLabel(str(value))
        self.lbl.setAlignment(Qt.AlignCenter)
        self.lbl.setMinimumWidth(22)
        self.lbl.setStyleSheet("font-weight: 700;")
        lay.addWidget(self.minus)
        lay.addWidget(self.lbl)
        lay.addWidget(self.plus)
        self.minus.clicked.connect(lambda: self._step(-1))
        self.plus.clicked.connect(lambda: self._step(1))

    def set_value(self, v):
        """Меняет значение без сигнала changed."""
        self.value = max(self.minimum, min(self.maximum, int(v)))
        self.lbl.setText(str(self.value))

    def _step(self, d):
        v = max(self.minimum, min(self.maximum, self.value + d))
        if v != self.value:
            self.value = v
            self.lbl.setText(str(v))
            self.changed.emit(v)


# ================================================================ графики
class BarChart(QWidget):
    """Столбчатая диаграмма с подсказкой при наведении."""

    def __init__(self, parent=None, color=T.ACCENT, value_fmt=money):
        super().__init__(parent)
        self.data = []
        self.color = QColor(color)
        self.value_fmt = value_fmt
        self.hover = -1
        self.setMouseTracking(True)
        self.setMinimumHeight(220)
        self._bars = []

    def set_data(self, data):
        self.data = [(str(l), float(v or 0)) for l, v in data]
        self.hover = -1
        self.update()

    def mouseMoveEvent(self, e):
        idx = -1
        for i, rect in enumerate(self._bars):
            if rect.left() - 2 <= e.x() <= rect.right() + 2:
                idx = i
                break
        if idx != self.hover:
            self.hover = idx
            self.update()
            if idx >= 0:
                lbl, val = self.data[idx]
                QToolTip.showText(e.globalPos(), "{}\n{}".format(lbl, self.value_fmt(val)), self)
            else:
                QToolTip.hideText()

    def leaveEvent(self, _):
        self.hover = -1
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        left, right, top, bottom = 58, 10, 12, 28
        self._bars = []
        if not self.data:
            p.setPen(QColor(T.MUTED))
            p.drawText(self.rect(), Qt.AlignCenter, "Нет данных за период")
            return
        mx = max(v for _, v in self.data) or 1
        step = self._nice_step(mx / 4)
        top_val = step * (int(mx / step) + 1)
        ph = h - top - bottom
        p.setFont(T.font(8))
        for i in range(5):
            val = top_val * i / 4
            y = top + ph - ph * i / 4
            p.setPen(QPen(QColor("#EFE8E0"), 1, Qt.DashLine if i else Qt.SolidLine))
            p.drawLine(left, int(y), w - right, int(y))
            p.setPen(QColor(T.MUTED))
            txt = "{:,.0f}".format(val).replace(",", " ")
            if val >= 10000:
                txt = "{:,.0f}k".format(val / 1000).replace(",", " ")
            p.drawText(QRectF(0, y - 8, left - 8, 16), Qt.AlignRight | Qt.AlignVCenter, txt)
        n = len(self.data)
        slot = (w - left - right) / n
        bw = max(4.0, min(34.0, slot * 0.62))
        label_every = max(1, int(round(40 / slot))) if slot < 40 else 1
        for i, (lbl, val) in enumerate(self.data):
            bh = ph * (val / top_val) if top_val else 0
            x = left + slot * i + (slot - bw) / 2
            rect = QRectF(x, top + ph - bh, bw, bh)
            self._bars.append(QRectF(left + slot * i, top, slot, ph))
            c = QColor(self.color)
            if self.hover not in (-1, i):
                c.setAlpha(110)
            grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            grad.setColorAt(0, c.lighter(115))
            grad.setColorAt(1, c)
            path = QPainterPath()
            rr = min(6.0, bw / 2)
            path.addRoundedRect(rect, rr, rr)
            if bh > rr:
                path.addRect(QRectF(rect.left(), rect.bottom() - rr, rect.width(), rr))
            p.fillPath(path.simplified(), QBrush(grad))
            if i % label_every == 0:
                p.setPen(QColor(T.MUTED))
                p.drawText(QRectF(left + slot * i - 20, h - bottom + 6, slot + 40, 16),
                           Qt.AlignHCenter | Qt.AlignTop, lbl)

    @staticmethod
    def _nice_step(raw):
        if raw <= 0:
            return 1
        import math
        exp = 10 ** math.floor(math.log10(raw))
        for m in (1, 2, 2.5, 5, 10):
            if raw <= m * exp:
                return m * exp
        return 10 * exp


class HBar(QWidget):
    """Строка «подпись — полоса — значение»."""

    def __init__(self, text, value, maximum, value_text, color=T.ACCENT, label_width=150, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 2, 0, 2)
        lay.setSpacing(10)
        name = label(text)
        name.setFixedWidth(label_width)
        name.setToolTip(text)
        lay.addWidget(name)
        bar = QProgressBar()
        bar.setTextVisible(False)
        bar.setFixedHeight(8)
        bar.setMaximum(1000)
        bar.setValue(int(1000 * float(value) / float(maximum)) if maximum else 0)
        bar.setStyleSheet("QProgressBar::chunk {{ background: {}; border-radius: 4px; }}".format(color))
        lay.addWidget(bar, 1)
        v = label(value_text)
        v.setStyleSheet("font-weight: 700;")
        v.setMinimumWidth(70)
        v.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lay.addWidget(v)


# ================================================================ состояния и сообщения
class EmptyState(QWidget):
    def __init__(self, icon_name, title, text="", parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 40, 20, 40)
        lay.setSpacing(8)
        lay.setAlignment(Qt.AlignCenter)
        ic = IconCircle(icon_name, T.ACCENT, size=72, icon_size=30)
        lay.addWidget(ic, 0, Qt.AlignHCenter)
        t = label(title, "sectionTitle", align=Qt.AlignCenter)
        lay.addWidget(t)
        if text:
            s = label(text, "muted", wrap=True, align=Qt.AlignCenter)
            s.setMaximumWidth(360)
            lay.addWidget(s, 0, Qt.AlignHCenter)


class Toast(QLabel):
    """Всплывающее уведомление в правом нижнем углу окна."""
    _active = []

    def __init__(self, parent, text, kind="success"):
        super().__init__(parent)
        colors = {"success": T.SUCCESS, "error": T.DANGER, "info": T.SIDEBAR, "warning": T.WARNING}
        self.setText(text)
        self.setWordWrap(True)
        self.setMaximumWidth(380)
        self.setStyleSheet("background: {}; color: white; border-radius: 12px; padding: 12px 18px; "
                           "font-weight: 600; font-size: 10pt;".format(colors.get(kind, T.SIDEBAR)))
        self.adjustSize()
        self.eff = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.eff)
        self.anim = QPropertyAnimation(self.eff, b"opacity", self)
        self.anim.setDuration(220)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        # уведомления, которые уже удалены Qt, из списка убираем (раньше обращение
        # к удалённому уведомлению роняло программу)
        Toast._active = [t for t in Toast._active
                         if is_alive(t) and t.parent() is parent and t.isVisible()][-4:]
        offset = sum(t.height() + 10 for t in Toast._active)
        Toast._active.append(self)
        self.destroyed.connect(Toast._forget)
        self.move(max(0, parent.width() - self.width() - 28),
                  max(0, parent.height() - self.height() - 28 - offset))
        self.show()
        self.raise_()
        self.anim.start()
        self._timer = QTimer(self)          # дочерний таймер удаляется вместе с уведомлением
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._fade)
        self._timer.start(3200)

    @staticmethod
    def _forget(*_):
        Toast._active = [t for t in Toast._active if is_alive(t)]

    def _fade(self):
        if not is_alive(self):
            return
        self.anim.setDirection(QPropertyAnimation.Backward)
        self.anim.setEasingCurve(QEasingCurve.InQuad)
        self.anim.finished.connect(self.deleteLater)
        self.anim.start()


def toast(widget, text, kind="success"):
    try:
        win = widget.window() if is_alive(widget) else None
        if win is not None and is_alive(win):
            Toast(win, text, kind)
    except RuntimeError:
        pass


def _msg(parent, title, text, icon_kind, buttons):
    if not is_alive(parent):
        parent = None
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(text)
    box.setIcon(icon_kind)
    result = {}
    for txt, role, kind in buttons:
        b = box.addButton(txt, role)
        if kind:
            b.setObjectName(kind)
        b.setCursor(Qt.PointingHandCursor)
        b.setMinimumWidth(110)
        result[b] = role
    box.exec_()
    return result.get(box.clickedButton())


def confirm(parent, title, text, ok_text="Да", danger=False):
    role = _msg(parent, title, text, QMessageBox.Question,
                [(ok_text, QMessageBox.AcceptRole, "danger" if danger else "primary"),
                 ("Отмена", QMessageBox.RejectRole, None)])
    return role == QMessageBox.AcceptRole


def show_error(parent, text, title="Ошибка"):
    _msg(parent, title, str(text), QMessageBox.Warning, [("Понятно", QMessageBox.AcceptRole, "primary")])


# ================================================================ формы и таблицы
class FormDialog(QDialog):
    """Базовый диалог с заголовком, формой и кнопками."""

    def __init__(self, parent, title, subtitle="", width=460):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(width)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 22)
        root.setSpacing(14)
        root.addWidget(label(title, "sectionTitle"))
        if subtitle:
            root.addWidget(label(subtitle, "muted", wrap=True))
        self.form = QFormLayout()
        self.form.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.form.setHorizontalSpacing(16)
        self.form.setVerticalSpacing(12)
        root.addLayout(self.form)
        self.body = QVBoxLayout()
        self.body.setSpacing(10)
        root.addLayout(self.body)
        root.addStretch(1)
        btns = QHBoxLayout()
        btns.addStretch(1)
        self.cancel_btn = button("Отмена", slot=self.reject)
        self.ok_btn = button("Сохранить", "primary", "fa5s.check", slot=self.on_accept)
        self.ok_btn.setDefault(True)
        btns.addWidget(self.cancel_btn)
        btns.addWidget(self.ok_btn)
        root.addLayout(btns)

    def add_row(self, text, widget):
        lbl = label(text, "muted")
        self.form.addRow(lbl, widget)
        return widget

    def on_accept(self):
        self.accept()


class CalendarDateField(QWidget):
    """Поле даты: ручной ввод dd.MM.yyyy + кнопка с календарём."""

    dateChanged = pyqtSignal(QDate)

    def __init__(self, date, parent=None):
        super().__init__(parent)
        self._date = QDate(date)
        self._min = QDate(2000, 1, 1)
        self._max = QDate(9999, 12, 31)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)

        self.edit = QLineEdit(self._date.toString("dd.MM.yyyy"))
        self.edit.setObjectName("authInput")
        self.edit.setFixedWidth(110)
        self.edit.setAlignment(Qt.AlignCenter)
        self.edit.setPlaceholderText("дд.мм.гггг")
        self.edit.editingFinished.connect(self._parse_text)
        lay.addWidget(self.edit)

        self.btn = QPushButton()
        self.btn.setObjectName("iconButton")
        self.btn.setCursor(Qt.PointingHandCursor)
        self.btn.setIcon(icon("fa5s.calendar-alt", T.MUTED))
        self.btn.setIconSize(QSize(15, 15))
        self.btn.setToolTip("Выбрать дату в календаре")
        lay.addWidget(self.btn)

        self._menu = QMenu(self)
        self._calendar = QCalendarWidget(self._menu)
        self._calendar.setDateEditEnabled(False)
        action = QWidgetAction(self._menu)
        action.setDefaultWidget(self._calendar)
        self._menu.addAction(action)
        self.btn.setMenu(self._menu)
        self._menu.aboutToShow.connect(self._sync_calendar)
        self._calendar.clicked.connect(self._choose_date)
        self._calendar.activated.connect(self._choose_date)
        self._sync_calendar()

    # --- API, совместимый с прежним CalendarDateField
    def date(self):
        return QDate(self._date)

    def _allowed(self, d):
        return d.isValid() and self._min <= d <= self._max

    def setDate(self, date):
        if self._allowed(date) and date != self._date:
            self._date = QDate(date)
            self.edit.setText(self._date.toString("dd.MM.yyyy"))
            self._sync_calendar()
            self.dateChanged.emit(QDate(self._date))

    def setMinimumDate(self, date):
        self._min = QDate(date)
        self._calendar.setMinimumDate(self._min)
        if self._date < self._min:
            self.setDate(self._min)

    def setMaximumDate(self, date):
        self._max = QDate(date)
        self._calendar.setMaximumDate(self._max)
        if self._date > self._max:
            self.setDate(self._max)

    # --- внутреннее
    def _parse_text(self):
        text = self.edit.text().strip()
        d = QDate.fromString(text, "dd.MM.yyyy")
        if not d.isValid():
            self.edit.setText(self._date.toString("dd.MM.yyyy"))
            return
        if not self._allowed(d):
            self.edit.setText(self._date.toString("dd.MM.yyyy"))
            return
        self.setDate(d)

    def _sync_calendar(self):
        self._calendar.setSelectedDate(self._date)
        self._calendar.setCurrentPage(self._date.year(), self._date.month())

    def _choose_date(self, date):
        if not self._allowed(date):
            return
        self._menu.close()
        self.setDate(date)


class ContentTable(QTableWidget):
    """Таблица с растягиваемой колонкой, не сжимающей вложенные виджеты."""

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_stretch_column()

    def fit_stretch_column(self):
        info = getattr(self, "_widget_stretch", None)
        if info is None:
            return
        column, minimum = info
        used = sum(self.columnWidth(i) for i in range(self.columnCount()) if i != column)
        self.setColumnWidth(column, max(minimum, self.viewport().width() - used))


def make_table(headers, stretch=0, row_height=46):
    t = ContentTable(0, len(headers))
    t._stretch_column = stretch
    t.setHorizontalHeaderLabels([h.upper() for h in headers])
    t.verticalHeader().setVisible(False)
    t.verticalHeader().setDefaultSectionSize(row_height)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.setAlternatingRowColors(True)
    t.setShowGrid(False)
    t.setFocusPolicy(Qt.NoFocus)
    t.setWordWrap(False)
    hh = t.horizontalHeader()
    hh.setHighlightSections(False)
    hh.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    for i in range(len(headers)):
        hh.setSectionResizeMode(i, QHeaderView.Stretch if stretch is not None and i == stretch
                                else QHeaderView.ResizeToContents)
    return t


def fit_widget_columns(table, extra=28):
    """Учитывает размер реальных виджетов и отступы их собственных layout."""
    hh = table.horizontalHeader()
    for c in range(table.columnCount()):
        widths = []
        for r in range(table.rowCount()):
            w = table.cellWidget(r, c)
            if w is None:
                continue
            for child in w.findChildren(QWidget):
                child.ensurePolished()
            w.ensurePolished()
            if w.layout() is not None:
                w.layout().invalidate()
                w.layout().activate()
            widths.append(max(w.sizeHint().width(), w.minimumSizeHint().width(), w.minimumWidth()))
        if not widths:
            continue
        need = max(max(widths) + extra, hh.sectionSizeHint(c), table.sizeHintForColumn(c))
        if c == getattr(table, "_stretch_column", None):
            # Сначала измеряем и фиксируем остальные колонки, затем рассчитываем
            # доступную ширину для первой (она продолжает реагировать на размер окна).
            table._widget_stretch = (c, need)
        else:
            hh.setSectionResizeMode(c, QHeaderView.Fixed)
            table.setColumnWidth(c, need)
    if getattr(table, "_widget_stretch", None) is not None:
        c, _ = table._widget_stretch
        hh.setSectionResizeMode(c, QHeaderView.Fixed)
        table.fit_stretch_column()


def table_item(text, data=None, align=None, color=None, bold=False):
    it = QTableWidgetItem(str(text))
    if data is not None:
        it.setData(Qt.UserRole, data)
    it.setTextAlignment(int(align or (Qt.AlignLeft | Qt.AlignVCenter)))
    if color:
        it.setForeground(QColor(color))
    if bold:
        f = it.font()
        f.setBold(True)
        it.setFont(f)
    return it


def search_box(placeholder="Поиск…", width=260):
    e = QLineEdit()
    e.setObjectName("search")
    e.setPlaceholderText(placeholder)
    e.addAction(icon("fa5s.search", T.MUTED), QLineEdit.LeadingPosition)
    e.setClearButtonEnabled(True)
    e.setFixedWidth(width)
    return e


class ResponsiveGrid(QWidget):
    """Сетка карточек, которая сама подбирает число колонок по ширине."""

    def __init__(self, min_card_width=230, spacing=16, parent=None):
        super().__init__(parent)
        self.min_w = min_card_width
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(spacing)
        self.widgets = []
        self.cols = 0

    def set_widgets(self, widgets):
        for w in self.widgets:
            if is_alive(w):
                self.grid.removeWidget(w)
            dispose(w)
        self.widgets = list(widgets)
        self.cols = 0
        self._relayout()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._relayout()

    def _relayout(self):
        width = max(self.width(), self.min_w)
        cols = max(1, int((width + self.grid.spacing()) // (self.min_w + self.grid.spacing())))
        self.widgets = [w for w in self.widgets if is_alive(w)]
        if cols == self.cols and all(self.grid.indexOf(w) >= 0 for w in self.widgets):
            return
        self.cols = cols
        for w in self.widgets:
            self.grid.removeWidget(w)
        for i in range(self.grid.columnCount()):
            self.grid.setColumnStretch(i, 0)
        for i, w in enumerate(self.widgets):
            self.grid.addWidget(w, i // cols, i % cols)
        for c in range(cols):
            self.grid.setColumnStretch(c, 1)
        self.grid.setRowStretch(self.grid.rowCount(), 1)


class SaleToggle(QPushButton):
    """Крупный переключатель «В продаже / В стоп-листе» для таблиц."""

    def __init__(self, on, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumWidth(140)
        self.setFixedHeight(32)
        self.setChecked(bool(on))
        self._update()
        self.toggled.connect(lambda _: self._update())

    def _update(self):
        on = self.isChecked()
        self.setText("В продаже" if on else "В стоп-листе")
        self.setIcon(icon("fa5s.check-circle" if on else "fa5s.ban", T.SUCCESS if on else T.DANGER))
        self.setIconSize(QSize(14, 14))
        fg, bg, border = (T.SUCCESS, T.SUCCESS_SOFT, "#BFE0CD") if on else (T.DANGER, T.DANGER_SOFT, "#EBC9C5")
        self.setToolTip("Нажмите, чтобы {}".format("поставить в стоп-лист" if on else "вернуть в продажу"))
        self.setStyleSheet(
            "QPushButton {{ color: {fg}; background: {bg}; border: 1px solid {bd}; border-radius: 16px; "
            "padding: 4px 14px; font-weight: 700; text-align: left; }}"
            "QPushButton:hover {{ border: 1px solid {fg}; }}".format(fg=fg, bg=bg, bd=border))
