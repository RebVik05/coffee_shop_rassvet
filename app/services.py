"""Бизнес-логика: работа с пользователями, меню, складом, заказами и отчётами."""
import hashlib
import json
import secrets

from .db import DbError

# Названия ролей, статусов и единиц хранятся в справочниках БД (roles, order_statuses, units).
# Здесь — значения по умолчанию; после подключения они перечитываются из базы (load_reference).
ROLE_NAMES = {"admin": "Администратор", "cashier": "Кассир", "client": "Клиент"}
STATUS_NAMES = {"accepted": "Принят", "preparing": "Готовится",
                "issued": "Выдан", "cancelled": "Отменён"}
UNITS = ["г", "мл", "шт"]

USER_COLS = "id, login, password_hash, salt, last_name, first_name, middle_name, full_name, phone, " \
            "role, role_name, role_order, is_active, created_at"


def load_reference(db):
    """Перечитывает справочники из БД (словари обновляются на месте)."""
    try:
        roles = db.query("SELECT code, name FROM roles ORDER BY sort_order, name")
        statuses = db.query("SELECT code, name FROM order_statuses ORDER BY sort_order")
        units = db.query("SELECT code FROM units ORDER BY code")
    except DbError:
        return
    if roles:
        ROLE_NAMES.clear()
        ROLE_NAMES.update((r["code"], r["name"]) for r in roles)
    if statuses:
        STATUS_NAMES.clear()
        STATUS_NAMES.update((r["code"], r["name"]) for r in statuses)
    if units:
        UNITS[:] = [u["code"] for u in units]


def hash_password(salt, password):
    return hashlib.sha256((salt + password).encode("utf-8")).hexdigest()


# =================================================================== пользователи
def authenticate(db, login, password):
    login = (login or "").strip()
    if not login or not password:
        raise DbError("Введите логин и пароль")
    user = db.one("SELECT " + USER_COLS + " FROM v_users WHERE lower(login) = lower(%s)", (login,))
    if not user or user["password_hash"].strip() != hash_password(user["salt"], password):
        raise DbError("Неверный логин или пароль")
    if not user["is_active"]:
        raise DbError("Учётная запись заблокирована администратором")
    return user


def register_client(db, login, password, last_name, first_name, middle_name, phone):
    data = {"login": login, "password": password, "last_name": last_name, "first_name": first_name,
            "middle_name": middle_name, "phone": phone}
    _clean_user(data, required_password=True)
    if db.scalar("SELECT 1 FROM users WHERE lower(login) = lower(%s)", (data["login"],)):
        raise DbError("Логин «{}» уже занят".format(data["login"]))
    salt = secrets.token_hex(4)
    uid = db.scalar(
        "INSERT INTO users(login, salt, password_hash, last_name, first_name, middle_name, phone, role) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, 'client') RETURNING id",
        (data["login"], salt, hash_password(salt, data["password"]), data["last_name"], data["first_name"],
         data["middle_name"], data["phone"]))
    return db.one("SELECT " + USER_COLS + " FROM v_users WHERE id = %s", (uid,))


def _clean_user(data, required_password):
    """Проверяет и нормализует поля пользователя (изменяет словарь на месте)."""
    for key in ("login", "last_name", "first_name", "middle_name", "phone"):
        data[key] = " ".join((data.get(key) or "").split())
    data["password"] = data.get("password") or ""
    if len(data["login"]) < 3:
        raise DbError("Логин должен содержать не менее 3 символов")
    if " " in data["login"]:
        raise DbError("Логин не должен содержать пробелов")
    if len(data["login"]) > 50:
        raise DbError("Логин слишком длинный (не более 50 символов)")
    if not data["last_name"]:
        raise DbError("Укажите фамилию")
    if not data["first_name"]:
        raise DbError("Укажите имя")
    for key, title in (("last_name", "Фамилия"), ("first_name", "Имя"), ("middle_name", "Отчество")):
        if len(data[key]) > 40:
            raise DbError("{}: не более 40 символов".format(title))
    if len(data["phone"]) > 20:
        raise DbError("Телефон: не более 20 символов")
    if required_password and not data["password"]:
        raise DbError("Укажите пароль")
    if data["password"] and len(data["password"]) < 5:
        raise DbError("Пароль должен содержать не менее 5 символов")
    data["middle_name"] = data["middle_name"] or None
    data["phone"] = data["phone"] or None
    return data


def _like(search):
    s = (search or "").replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return "%" + s + "%"


def list_users(db, search=""):
    search = (search or "").strip()
    return db.query(
        "SELECT u.id, u.login, u.last_name, u.first_name, u.middle_name, u.full_name, u.phone, u.role, "
        "u.role_name, u.is_active, u.created_at, "
        "(SELECT COUNT(*) FROM orders o WHERE o.client_id = u.id) AS orders_count "
        "FROM v_users u WHERE %s = '' OR u.login ILIKE %s OR u.full_name ILIKE %s "
        "ORDER BY u.role_order, u.full_name",
        (search, _like(search), _like(search)))


def save_user(db, data, user_id=None):
    data = _clean_user(dict(data), required_password=user_id is None)
    if data.get("role") not in ROLE_NAMES:
        raise DbError("Выберите роль")
    if db.scalar("SELECT 1 FROM users WHERE lower(login) = lower(%s) AND id IS DISTINCT FROM %s",
                 (data["login"], user_id)):
        raise DbError("Логин «{}» уже занят".format(data["login"]))
    if user_id is None:
        salt = secrets.token_hex(4)
        db.execute(
            "INSERT INTO users(login, salt, password_hash, last_name, first_name, middle_name, phone, "
            "role, is_active) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (data["login"], salt, hash_password(salt, data["password"]), data["last_name"],
             data["first_name"], data["middle_name"], data["phone"], data["role"], data["is_active"]))
    else:
        with db.transaction() as cur:
            cur.execute("UPDATE users SET login=%s, last_name=%s, first_name=%s, middle_name=%s, phone=%s, "
                        "role=%s, is_active=%s WHERE id=%s",
                        (data["login"], data["last_name"], data["first_name"], data["middle_name"],
                         data["phone"], data["role"], data["is_active"], user_id))
            if cur.rowcount == 0:
                raise DbError("Пользователь не найден (возможно, он был удалён)")
            if data.get("password"):
                salt = secrets.token_hex(4)
                cur.execute("UPDATE users SET salt=%s, password_hash=%s WHERE id=%s",
                            (salt, hash_password(salt, data["password"]), user_id))


def delete_user(db, user_id):
    if db.scalar("SELECT 1 FROM orders WHERE client_id = %s LIMIT 1", (user_id,)):
        raise DbError("У пользователя есть заказы, поэтому удалить его нельзя. "
                      "Заблокируйте учётную запись — войти в систему он не сможет.")
    db.execute("DELETE FROM users WHERE id = %s", (user_id,))


# =================================================================== меню
def list_categories(db):
    return db.query("SELECT c.*, (SELECT COUNT(*) FROM menu_items m WHERE m.category_id = c.id) AS items "
                    "FROM categories c ORDER BY sort_order, name")


def save_category(db, name, icon, color, sort_order, cat_id=None):
    name = " ".join((name or "").split())
    if not name:
        raise DbError("Укажите название категории")
    if len(name) > 60:
        raise DbError("Название категории: не более 60 символов")
    if cat_id is None:
        db.execute("INSERT INTO categories(name, icon, color, sort_order) VALUES (%s,%s,%s,%s)",
                   (name.strip(), icon, color, sort_order))
    else:
        db.execute("UPDATE categories SET name=%s, icon=%s, color=%s, sort_order=%s WHERE id=%s",
                   (name.strip(), icon, color, sort_order, cat_id))


def delete_category(db, cat_id):
    if db.scalar("SELECT 1 FROM menu_items WHERE category_id = %s LIMIT 1", (cat_id,)):
        raise DbError("В категории есть позиции меню — сначала перенесите или удалите их")
    db.execute("DELETE FROM categories WHERE id = %s", (cat_id,))


def list_menu(db, only_available=False):
    sql = ("SELECT v.*, COALESCE((SELECT ROUND(AVG(r.rating), 1) FROM reviews r "
           "  JOIN order_items oi ON oi.order_id = r.order_id "
           "  WHERE oi.menu_item_id = v.id AND r.is_published), 0) AS rating "
           "FROM v_menu v ")
    if only_available:
        sql += "WHERE v.is_available "
    sql += "ORDER BY v.sort_order, v.category, v.name"
    return db.query(sql)


def get_recipe(db, item_id):
    return db.query("SELECT r.product_id, p.name, p.unit, r.quantity FROM recipes r "
                    "JOIN products p ON p.id = r.product_id WHERE r.menu_item_id = %s ORDER BY p.name",
                    (item_id,))


def save_menu_item(db, data, recipe, item_id=None):
    if data.get("category_id") is None:
        raise DbError("Сначала создайте категорию меню и выберите её")
    if not data["name"].strip():
        raise DbError("Укажите название позиции")
    if len(data["name"].strip()) > 80:
        raise DbError("Название позиции: не более 80 символов")
    if len(data["portion"].strip()) > 20:
        raise DbError("Порция: не более 20 символов")
    if data["price"] <= 0:
        raise DbError("Цена должна быть больше нуля")
    with db.transaction() as cur:
        if item_id is None:
            cur.execute("INSERT INTO menu_items(category_id, name, description, portion, price, is_available) "
                        "VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",
                        (data["category_id"], data["name"].strip(), data["description"].strip() or None,
                         data["portion"].strip() or None, data["price"], data["is_available"]))
            item_id = cur.fetchone()[0]
        else:
            cur.execute("UPDATE menu_items SET category_id=%s, name=%s, description=%s, portion=%s, "
                        "price=%s, is_available=%s WHERE id=%s",
                        (data["category_id"], data["name"].strip(), data["description"].strip() or None,
                         data["portion"].strip() or None, data["price"], data["is_available"], item_id))
            cur.execute("DELETE FROM recipes WHERE menu_item_id = %s", (item_id,))
        for product_id, qty in recipe:
            cur.execute("INSERT INTO recipes(menu_item_id, product_id, quantity) VALUES (%s,%s,%s)",
                        (item_id, product_id, qty))
    return item_id


def set_item_available(db, item_id, available):
    db.execute("UPDATE menu_items SET is_available = %s WHERE id = %s", (available, item_id))


def delete_menu_item(db, item_id):
    if db.scalar("SELECT 1 FROM order_items WHERE menu_item_id = %s LIMIT 1", (item_id,)):
        raise DbError("Позиция уже встречается в заказах и не может быть удалена. "
                      "Снимите её с продажи — она перестанет отображаться клиентам.")
    db.execute("DELETE FROM menu_items WHERE id = %s", (item_id,))


# =================================================================== склад
def list_products(db, search=""):
    search = (search or "").strip()
    return db.query(
        "SELECT p.*, fn_product_reserved(p.id) AS reserved, "
        "(SELECT COUNT(*) FROM recipes r WHERE r.product_id = p.id) AS used_in "
        "FROM products p WHERE %s = '' OR p.name ILIKE %s ORDER BY p.name",
        (search, _like(search)))


def save_product(db, name, unit, stock, min_stock, product_id=None):
    name = " ".join((name or "").split())
    if not name:
        raise DbError("Укажите название продукта")
    if len(name) > 80:
        raise DbError("Название продукта: не более 80 символов")
    if unit not in UNITS:
        raise DbError("Выберите единицу измерения")
    if product_id is None:
        db.execute("INSERT INTO products(name, unit, stock, min_stock) VALUES (%s,%s,%s,%s)",
                   (name.strip(), unit, stock, min_stock))
    else:
        db.execute("UPDATE products SET name=%s, unit=%s, min_stock=%s WHERE id=%s",
                   (name.strip(), unit, min_stock, product_id))


def adjust_stock(db, product_id, delta):
    db.execute("CALL sp_adjust_stock(%s, %s)", (product_id, delta))


def delete_product(db, product_id):
    if db.scalar("SELECT 1 FROM recipes WHERE product_id = %s LIMIT 1", (product_id,)):
        raise DbError("Продукт используется в технологических картах. "
                      "Сначала уберите его из рецептов.")
    db.execute("DELETE FROM products WHERE id = %s", (product_id,))


# =================================================================== заказы
def create_order(db, client_id, cart, comment=""):
    """cart: {menu_item_id: qty}"""
    items = [{"item": int(k), "qty": int(v)} for k, v in cart.items() if v > 0]
    if not items:
        raise DbError("Корзина пуста")
    if any(i["qty"] > 50 for i in items):
        raise DbError("Одной позиции можно заказать не более 50 штук")
    comment = (comment or "").strip()[:200]
    return db.scalar("SELECT fn_create_order(%s, %s::jsonb, %s)",
                     (client_id, json.dumps(items), comment))


def _attach_items(db, orders):
    if not orders:
        return orders
    ids = [o["id"] for o in orders]
    rows = db.query("SELECT oi.order_id, m.name, oi.quantity, oi.price FROM order_items oi "
                    "JOIN menu_items m ON m.id = oi.menu_item_id WHERE oi.order_id = ANY(%s) "
                    "ORDER BY m.name", (ids,))
    by_order = {}
    for r in rows:
        by_order.setdefault(r["order_id"], []).append(r)
    for o in orders:
        o["items"] = by_order.get(o["id"], [])
    return orders


def client_orders(db, client_id):
    orders = db.query(
        "SELECT o.*, r.rating, r.text AS review_text, r.is_published "
        "FROM v_orders o LEFT JOIN reviews r ON r.order_id = o.id "
        "WHERE o.client_id = %s ORDER BY o.created_at DESC LIMIT 100", (client_id,))
    return _attach_items(db, orders)


def queue_orders(db):
    orders = db.query(
        "SELECT o.*, u.full_name AS client_name, c.full_name AS cashier_name, "
        "EXTRACT(EPOCH FROM (now() - o.created_at))::INT AS age_sec "
        "FROM v_orders o JOIN v_users u ON u.id = o.client_id "
        "LEFT JOIN v_users c ON c.id = o.cashier_id "
        "WHERE o.status IN ('accepted','preparing') "
        "   OR (o.status IN ('issued','cancelled') AND o.created_at::date = current_date) "
        "ORDER BY o.created_at")
    return _attach_items(db, orders)


def set_order_status(db, order_id, status, cashier_id):
    if status not in STATUS_NAMES:
        raise DbError("Неизвестный статус заказа")
    db.execute("CALL sp_set_order_status(%s, %s, %s)", (order_id, status, cashier_id))


def cancel_own_order(db, order_id, client_id):
    st = db.scalar("SELECT status FROM orders WHERE id=%s AND client_id=%s", (order_id, client_id))
    if st != "accepted":
        raise DbError("Отменить можно только заказ, который ещё не начали готовить")
    with db.transaction() as cur:
        cur.execute("SELECT status FROM orders WHERE id = %s AND client_id = %s FOR UPDATE",
                    (order_id, client_id))
        row = cur.fetchone()
        if not row or row[0] != "accepted":
            raise DbError("Заказ уже начали готовить — отменить его можно только у кассира")
        cur.execute("CALL sp_set_order_status(%s, 'cancelled', NULL)", (order_id,))


def today_stats(db):
    return db.one(
        "SELECT COUNT(*) FILTER (WHERE status = 'issued') AS issued, "
        "COALESCE(SUM(total) FILTER (WHERE status = 'issued'), 0) AS revenue, "
        "COUNT(*) FILTER (WHERE status IN ('accepted','preparing')) AS in_queue "
        "FROM v_orders WHERE created_at::date = current_date")


# =================================================================== отзывы
def add_review(db, order_id, client_id, rating, text):
    if not 1 <= int(rating or 0) <= 5:
        raise DbError("Поставьте оценку от 1 до 5 звёзд")
    db.scalar("SELECT fn_add_review(%s, %s, %s, %s)", (order_id, client_id, int(rating), (text or "").strip()))


def list_reviews(db, only_published=False, only_new=False):
    sql = ("SELECT r.*, u.full_name AS client_name, o.total, "
           "(SELECT string_agg(m.name || CASE WHEN oi.quantity > 1 THEN ' ×' || oi.quantity ELSE '' END, ', ') "
           "   FROM order_items oi JOIN menu_items m ON m.id = oi.menu_item_id WHERE oi.order_id = r.order_id) AS items "
           "FROM v_reviews r JOIN v_users u ON u.id = r.client_id JOIN v_orders o ON o.id = r.order_id ")
    if only_published:
        sql += "WHERE r.is_published "
    elif only_new:
        sql += "WHERE NOT r.is_published "
    sql += "ORDER BY r.created_at DESC LIMIT 300"
    return db.query(sql)


def set_review_published(db, review_id, published):
    db.execute("UPDATE reviews SET is_published = %s WHERE id = %s", (published, review_id))


def delete_review(db, review_id):
    db.execute("DELETE FROM reviews WHERE id = %s", (review_id,))


def reviews_summary(db):
    return db.one("SELECT COALESCE(ROUND(AVG(rating), 2), 0) AS avg, COUNT(*) AS cnt "
                  "FROM reviews WHERE is_published")


# =================================================================== отчёты
def report_revenue(db, d1, d2):
    return db.query("SELECT * FROM fn_report_revenue(%s, %s)", (d1, d2))


def report_popular(db, d1, d2):
    return db.query("SELECT * FROM fn_report_popular(%s, %s)", (d1, d2))


def report_consumption(db, d1, d2):
    return db.query("SELECT * FROM fn_report_consumption(%s, %s)", (d1, d2))


def report_reviews(db, d1, d2):
    return db.query("SELECT * FROM fn_report_reviews(%s, %s)", (d1, d2))


def dashboard(db):
    kpi = db.one(
        "SELECT COALESCE(SUM(total) FILTER (WHERE created_at >= current_date - 6), 0) AS rev7, "
        "COALESCE(SUM(total) FILTER (WHERE created_at >= current_date - 13 AND created_at < current_date - 6), 0) AS rev_prev, "
        "COUNT(*) FILTER (WHERE created_at >= current_date - 6) AS orders7, "
        "COALESCE(ROUND(AVG(total) FILTER (WHERE created_at >= current_date - 6), 0), 0) AS avg7 "
        "FROM v_orders WHERE status = 'issued'")
    kpi["rating"] = db.scalar("SELECT COALESCE(ROUND(AVG(rating), 1), 0) FROM reviews WHERE is_published")
    kpi["new_reviews"] = db.scalar("SELECT COUNT(*) FROM reviews WHERE NOT is_published")
    kpi["low_stock"] = db.query("SELECT * FROM v_low_stock ORDER BY name")
    return kpi
