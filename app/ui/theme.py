"""Палитра, шрифты и таблица стилей приложения."""
import os

from PyQt5.QtGui import QColor, QFont, QFontDatabase

# --- палитра «кофейня»: тёплый светлый фон, тёмный эспрессо-сайдбар, карамельный акцент
BG = "#F6F2ED"
SURFACE = "#FFFFFF"
SURFACE_ALT = "#FBF8F4"
SIDEBAR = "#1E1814"
SIDEBAR_HOVER = "#2C241F"
SIDEBAR_TEXT = "#BFB3A8"
ACCENT = "#C8793B"
ACCENT_HOVER = "#B4692F"
ACCENT_SOFT = "#F6E7DA"
TEXT = "#2A211C"
MUTED = "#8C7F75"
BORDER = "#EAE1D7"
SUCCESS = "#3E9B6E"
SUCCESS_SOFT = "#E3F2EA"
WARNING = "#D9962B"
WARNING_SOFT = "#FBEFD9"
DANGER = "#C9524A"
DANGER_SOFT = "#F8E3E1"
INFO = "#4A7BD0"
INFO_SOFT = "#E4ECFA"

STATUS_COLORS = {
    "accepted": (INFO, INFO_SOFT),
    "preparing": (WARNING, WARNING_SOFT),
    "issued": (SUCCESS, SUCCESS_SOFT),
    "cancelled": (DANGER, DANGER_SOFT),
}

FONT_FAMILY = "Segoe UI"


def pick_font_family():
    global FONT_FAMILY
    families = set(QFontDatabase().families())
    for fam in ("Segoe UI Variable Text", "Segoe UI", "Inter", "Roboto", "Helvetica Neue", "Arial"):
        if fam in families:
            FONT_FAMILY = fam
            break
    return FONT_FAMILY


def font(size=10, weight=QFont.Normal):
    f = QFont(FONT_FAMILY)
    f.setPointSizeF(size)
    f.setWeight(weight)
    return f


def qcolor(hex_color, alpha=255):
    c = QColor(hex_color)
    c.setAlpha(alpha)
    return c


def _check_image():
    """PNG с галочкой для отмеченных флажков (создаётся один раз во временной папке)."""
    try:
        import tempfile
        import qtawesome as qta
        path = os.path.join(tempfile.gettempdir(), "rassvet_check.png")
        if not os.path.exists(path):
            qta.icon("fa5s.check", color="#FFFFFF").pixmap(28, 28).save(path, "PNG")
        return path.replace("\\", "/")
    except Exception:
        return ""


def stylesheet():
    check = _check_image()
    check_rule = "image: url({});".format(check) if check else ""
    return f"""
* {{
    font-family: "{FONT_FAMILY}";
    color: {TEXT};
    outline: none;
}}
QWidget#root, QMainWindow, QDialog {{ background: {BG}; }}
QToolTip {{
    background: {SIDEBAR}; color: #FFFFFF; border: none; padding: 6px 10px; border-radius: 6px;
}}

/* ---------------- сайдбар ---------------- */
QFrame#sidebar {{ background: {SIDEBAR}; }}
QLabel#brandTitle {{ color: #FFFFFF; font-size: 15pt; font-weight: 700; }}
QLabel#brandSub {{ color: {SIDEBAR_TEXT}; font-size: 8.5pt; }}
QLabel#navSection {{ color: #7D7067; font-size: 8pt; font-weight: 600; }}
QPushButton#navButton {{
    background: transparent; color: {SIDEBAR_TEXT}; border: none; border-radius: 10px;
    text-align: left; padding: 11px 14px; font-size: 10.5pt;
}}
QPushButton#navButton:hover {{ background: {SIDEBAR_HOVER}; color: #FFFFFF; }}
QPushButton#navButton:checked {{ background: {ACCENT}; color: #FFFFFF; font-weight: 600; }}
QFrame#userBox {{ background: {SIDEBAR_HOVER}; border-radius: 12px; }}
QLabel#userName {{ color: #FFFFFF; font-weight: 600; }}
QLabel#userRole {{ color: {SIDEBAR_TEXT}; font-size: 8.5pt; }}
QPushButton#logoutButton {{
    background: transparent; border: none; border-radius: 8px; padding: 6px;
}}
QPushButton#logoutButton:hover {{ background: #3A302A; }}

/* ---------------- заголовки ---------------- */
QLabel#pageTitle {{ font-size: 20pt; font-weight: 700; }}
QLabel#pageSubtitle {{ color: {MUTED}; font-size: 10pt; }}
QLabel#sectionTitle {{ font-size: 12.5pt; font-weight: 700; }}
QLabel#muted {{ color: {MUTED}; }}
QLabel#small {{ color: {MUTED}; font-size: 8.5pt; }}
QLabel#price {{ font-size: 13pt; font-weight: 700; }}
QLabel#bigNumber {{ font-size: 20pt; font-weight: 700; }}

/* ---------------- карточки ---------------- */
QFrame#card {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 16px; }}
QFrame#cardFlat {{ background: {SURFACE_ALT}; border: 1px solid {BORDER}; border-radius: 12px; }}
QFrame#ticket {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 14px; }}
QFrame#column {{ background: #EFE8E0; border-radius: 16px; }}
QFrame#divider {{ background: {BORDER}; max-height: 1px; min-height: 1px; border: none; }}

/* ---------------- кнопки ---------------- */
QPushButton {{
    background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 10px;
    padding: 8px 16px; font-size: 10pt; font-weight: 600;
}}
QPushButton:hover {{ background: {SURFACE_ALT}; border-color: #DCCFC2; }}
QPushButton:pressed {{ background: #F1EAE2; }}
QPushButton:disabled {{ color: #BCB2A9; background: #F4F0EB; border-color: #EEE8E1; }}
QPushButton#primary {{ background: {ACCENT}; color: #FFFFFF; border: none; }}
QPushButton#primary:hover {{ background: {ACCENT_HOVER}; }}
QPushButton#primary:disabled {{ background: #E3C7AE; color: #FFFFFF; }}
QPushButton#success {{ background: {SUCCESS}; color: #FFFFFF; border: none; }}
QPushButton#success:hover {{ background: #34855E; }}
QPushButton#danger {{ background: {SURFACE}; color: {DANGER}; border: 1px solid #EBC9C5; }}
QPushButton#danger:hover {{ background: {DANGER_SOFT}; }}
QPushButton#ghost {{ background: transparent; border: none; color: {MUTED}; padding: 6px 10px; }}
QPushButton#ghost:hover {{ background: #EFE8E0; color: {TEXT}; }}
QPushButton#iconButton {{ background: transparent; border: none; border-radius: 8px; padding: 6px; }}
QPushButton#iconButton:hover {{ background: #F1EAE2; }}
QPushButton#roundAdd {{
    background: {ACCENT}; border: none; border-radius: 17px; min-width: 34px; max-width: 34px;
    min-height: 34px; max-height: 34px; padding: 0;
}}
QPushButton#roundAdd:hover {{ background: {ACCENT_HOVER}; }}
QPushButton#roundAdd:disabled {{ background: #E6D8CB; }}
QPushButton#qtyButton {{
    background: {SURFACE_ALT}; border: 1px solid {BORDER}; border-radius: 13px; padding: 0;
    min-width: 26px; max-width: 26px; min-height: 26px; max-height: 26px;
}}
QPushButton#chip {{
    background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 17px;
    padding: 7px 16px; font-weight: 600; color: {MUTED};
}}
QPushButton#chip:hover {{ color: {TEXT}; border-color: #D9CBBD; }}
QPushButton#chip:checked {{ background: {SIDEBAR}; color: #FFFFFF; border-color: {SIDEBAR}; }}
QPushButton#tab {{
    background: transparent; border: none; border-bottom: 2px solid transparent; border-radius: 0;
    padding: 8px 4px; margin-right: 18px; color: {MUTED}; font-size: 10.5pt;
}}
QPushButton#tab:checked {{ color: {TEXT}; border-bottom: 2px solid {ACCENT}; }}

/* ---------------- поля ввода ---------------- */
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox, QDateEdit {{
    background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 10px;
    padding: 8px 12px; font-size: 10pt; selection-background-color: {ACCENT};
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus,
QDoubleSpinBox:focus, QComboBox:focus, QDateEdit:focus {{ border: 1px solid {ACCENT}; }}
QLineEdit#search {{ padding: 8px 12px 8px 6px; border-radius: 19px; min-height: 20px; }}
QLineEdit#authInput {{ padding: 11px 14px; border-radius: 12px; font-size: 10.5pt; background: {SURFACE_ALT}; }}
QLineEdit#authInput:focus {{ background: {SURFACE}; }}
QComboBox::drop-down, QDateEdit::drop-down {{ border: none; width: 26px; }}
QComboBox QAbstractItemView {{
    background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 8px; padding: 4px;
    selection-background-color: {ACCENT_SOFT}; selection-color: {TEXT};
}}
QSpinBox, QDoubleSpinBox, QDateEdit, QComboBox {{ min-height: 22px; padding-top: 6px; padding-bottom: 6px; }}
QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
    width: 18px; border: none;
}}
QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{
    width: 18px; height: 18px; border-radius: 5px; border: 1px solid #D5C8BB; background: {SURFACE};
}}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; {check_rule} }}

/* ---------------- таблицы ---------------- */
QTableWidget, QTableView {{
    background: {SURFACE}; border: none; gridline-color: transparent;
    selection-background-color: {ACCENT_SOFT}; selection-color: {TEXT};
    alternate-background-color: {SURFACE_ALT}; font-size: 10pt;
}}
QTableWidget::item {{ padding: 0 10px; border-bottom: 1px solid #F2ECE5; }}
QHeaderView::section {{
    background: {SURFACE}; color: {MUTED}; border: none; border-bottom: 1px solid {BORDER};
    padding: 10px; font-size: 8.5pt; font-weight: 700;
}}
QTableCornerButton::section {{ background: {SURFACE}; border: none; }}
QHeaderView {{ background: {SURFACE}; border: none; }}

/* ---------------- прокрутка ---------------- */
QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #D9CDC1; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #C7B7A8; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: #D9CDC1; border-radius: 4px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

/* ---------------- диалоги и сообщения ---------------- */
QMessageBox {{ background: {SURFACE}; }}
QMessageBox QLabel {{ font-size: 10pt; }}
QProgressBar {{
    background: #F0E9E1; border: none; border-radius: 4px; height: 8px; text-align: center;
}}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 4px; }}
QCalendarWidget QWidget {{ alternate-background-color: {SURFACE_ALT}; }}
QCalendarWidget QToolButton {{ color: {TEXT}; background: transparent; padding: 4px 8px; font-weight: 600; }}
QCalendarWidget QAbstractItemView:enabled {{ selection-background-color: {ACCENT}; selection-color: #FFFFFF; }}
"""
