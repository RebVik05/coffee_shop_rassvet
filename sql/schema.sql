-- =====================================================================
--  Кофейня «Рассвет»: управление заказами и учёт продаж
--  Схема базы данных PostgreSQL: таблицы, ограничения, индексы,
--  триггеры, функции и представления.
--
--  Все таблицы приведены к третьей нормальной форме (3НФ):
--   * 1НФ — все атрибуты атомарны (ФИО хранится тремя полями,
--           состав заказа вынесен в отдельную таблицу);
--   * 2НФ — в таблицах с составным ключом (recipes, order_items)
--           каждый неключевой атрибут зависит от всего ключа;
--   * 3НФ — нет транзитивных зависимостей и вычисляемых полей:
--           названия ролей, статусов и единиц измерения вынесены
--           в справочники; сумма заказа не хранится, а вычисляется
--           (представление v_orders); у отзыва нет поля «клиент»,
--           т.к. клиент однозначно определяется через заказ.
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. Справочник ролей пользователей
-- ---------------------------------------------------------------------
CREATE TABLE roles (
    code        VARCHAR(10) PRIMARY KEY,
    name        VARCHAR(30) NOT NULL UNIQUE,
    sort_order  SMALLINT    NOT NULL DEFAULT 0
);
COMMENT ON TABLE roles IS 'Справочник ролей пользователей';

-- ---------------------------------------------------------------------
-- 2. Пользователи системы
-- ---------------------------------------------------------------------
CREATE TABLE users (
    id             SERIAL PRIMARY KEY,
    login          VARCHAR(50)  NOT NULL UNIQUE,
    password_hash  CHAR(64)     NOT NULL,               -- sha256(salt || пароль)
    salt           VARCHAR(32)  NOT NULL,
    last_name      VARCHAR(40)  NOT NULL,               -- фамилия
    first_name     VARCHAR(40)  NOT NULL,               -- имя
    middle_name    VARCHAR(40),                         -- отчество (необязательно)
    phone          VARCHAR(20),
    role           VARCHAR(10)  NOT NULL DEFAULT 'client'
                   REFERENCES roles(code) ON UPDATE CASCADE ON DELETE RESTRICT,
    is_active      BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at     TIMESTAMP    NOT NULL DEFAULT now(),
    CONSTRAINT users_login_chk CHECK (length(trim(login)) >= 3),
    CONSTRAINT users_name_chk  CHECK (length(trim(last_name)) > 0 AND length(trim(first_name)) > 0)
);
COMMENT ON TABLE users IS 'Пользователи системы';
CREATE UNIQUE INDEX users_login_lower_uq ON users (lower(login));

-- ---------------------------------------------------------------------
-- 3. Категории меню
-- ---------------------------------------------------------------------
CREATE TABLE categories (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(60) NOT NULL UNIQUE,
    icon        VARCHAR(40) NOT NULL DEFAULT 'fa5s.mug-hot',   -- иконка qtawesome
    color       VARCHAR(9)  NOT NULL DEFAULT '#C8793B',        -- цвет плитки
    sort_order  INTEGER     NOT NULL DEFAULT 0
);
COMMENT ON TABLE categories IS 'Категории позиций меню';

-- ---------------------------------------------------------------------
-- 4. Позиции меню
-- ---------------------------------------------------------------------
CREATE TABLE menu_items (
    id            SERIAL PRIMARY KEY,
    category_id   INTEGER       NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    name          VARCHAR(80)   NOT NULL,
    description   TEXT,
    portion       VARCHAR(20),                                  -- «300 мл», «120 г»
    price         NUMERIC(10,2) NOT NULL CHECK (price > 0),
    is_available  BOOLEAN       NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMP     NOT NULL DEFAULT now(),
    UNIQUE (category_id, name)
);
COMMENT ON TABLE menu_items IS 'Позиции меню кофейни';

-- ---------------------------------------------------------------------
-- 5. Справочник единиц измерения
-- ---------------------------------------------------------------------
CREATE TABLE units (
    code  VARCHAR(5)  PRIMARY KEY,
    name  VARCHAR(20) NOT NULL UNIQUE
);
COMMENT ON TABLE units IS 'Справочник единиц измерения продуктов';

-- ---------------------------------------------------------------------
-- 6. Продукты на складе
-- ---------------------------------------------------------------------
CREATE TABLE products (
    id         SERIAL PRIMARY KEY,
    name       VARCHAR(80)   NOT NULL UNIQUE,
    unit       VARCHAR(5)    NOT NULL REFERENCES units(code) ON UPDATE CASCADE ON DELETE RESTRICT,
    stock      NUMERIC(12,3) NOT NULL DEFAULT 0,
    min_stock  NUMERIC(12,3) NOT NULL DEFAULT 0 CHECK (min_stock >= 0),
    CONSTRAINT products_stock_chk CHECK (stock >= 0)
);
COMMENT ON TABLE products IS 'Продукты (ингредиенты) и их остатки на складе';

-- ---------------------------------------------------------------------
-- 7. Технологические карты (рецепты): расход продукта на одну порцию
-- ---------------------------------------------------------------------
CREATE TABLE recipes (
    menu_item_id  INTEGER       NOT NULL REFERENCES menu_items(id) ON DELETE CASCADE,
    product_id    INTEGER       NOT NULL REFERENCES products(id)   ON DELETE RESTRICT,
    quantity      NUMERIC(10,3) NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (menu_item_id, product_id)
);
COMMENT ON TABLE recipes IS 'Технологические карты: норма расхода продуктов на порцию';

-- ---------------------------------------------------------------------
-- 8. Справочник статусов заказа и допустимых переходов между ними
-- ---------------------------------------------------------------------
CREATE TABLE order_statuses (
    code        VARCHAR(10) PRIMARY KEY,
    name        VARCHAR(30) NOT NULL UNIQUE,
    sort_order  SMALLINT    NOT NULL DEFAULT 0
);
COMMENT ON TABLE order_statuses IS 'Справочник статусов заказа';

CREATE TABLE order_status_transitions (
    from_status  VARCHAR(10) NOT NULL REFERENCES order_statuses(code) ON DELETE CASCADE,
    to_status    VARCHAR(10) NOT NULL REFERENCES order_statuses(code) ON DELETE CASCADE,
    PRIMARY KEY (from_status, to_status),
    CHECK (from_status <> to_status)
);
COMMENT ON TABLE order_status_transitions IS 'Допустимые переходы статусов заказа';

-- ---------------------------------------------------------------------
-- 9. Заказы (сумма заказа не хранится — см. представление v_orders)
-- ---------------------------------------------------------------------
CREATE TABLE orders (
    id          SERIAL PRIMARY KEY,
    client_id   INTEGER       NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    cashier_id  INTEGER       REFERENCES users(id) ON DELETE SET NULL,
    status      VARCHAR(10)   NOT NULL DEFAULT 'accepted'
                REFERENCES order_statuses(code) ON UPDATE CASCADE ON DELETE RESTRICT,
    created_at  TIMESTAMP     NOT NULL DEFAULT now(),
    issued_at   TIMESTAMP,
    comment     VARCHAR(200)
);
COMMENT ON TABLE orders IS 'Заказы клиентов';

-- ---------------------------------------------------------------------
-- 10. Состав заказа. Цена фиксируется на момент продажи: это
--     самостоятельный факт продажи, а не копия текущей цены меню.
-- ---------------------------------------------------------------------
CREATE TABLE order_items (
    order_id      INTEGER       NOT NULL REFERENCES orders(id)     ON DELETE CASCADE,
    menu_item_id  INTEGER       NOT NULL REFERENCES menu_items(id) ON DELETE RESTRICT,
    quantity      INTEGER       NOT NULL CHECK (quantity BETWEEN 1 AND 50),
    price         NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (price >= 0),
    PRIMARY KEY (order_id, menu_item_id)
);
COMMENT ON TABLE order_items IS 'Позиции, входящие в заказ';

-- ---------------------------------------------------------------------
-- 11. Отзывы гостей (один отзыв на выданный заказ; автор = клиент заказа)
-- ---------------------------------------------------------------------
CREATE TABLE reviews (
    id            SERIAL PRIMARY KEY,
    order_id      INTEGER   NOT NULL UNIQUE REFERENCES orders(id) ON DELETE CASCADE,
    rating        SMALLINT  NOT NULL CHECK (rating BETWEEN 1 AND 5),
    text          TEXT,
    is_published  BOOLEAN   NOT NULL DEFAULT FALSE,
    created_at    TIMESTAMP NOT NULL DEFAULT now()
);
COMMENT ON TABLE reviews IS 'Отзывы гостей о выполненных заказах';

-- Индексы для часто используемых выборок
CREATE INDEX idx_orders_status      ON orders(status);
CREATE INDEX idx_orders_created     ON orders(created_at);
CREATE INDEX idx_orders_client      ON orders(client_id);
CREATE INDEX idx_order_items_item   ON order_items(menu_item_id);
CREATE INDEX idx_menu_items_cat     ON menu_items(category_id);
CREATE INDEX idx_users_role         ON users(role);

-- Справочные данные (неизменяемая часть модели)
INSERT INTO roles(code, name, sort_order) VALUES
 ('admin', 'Администратор', 0), ('cashier', 'Кассир', 1), ('client', 'Клиент', 2);

INSERT INTO units(code, name) VALUES
 ('г', 'граммы'), ('мл', 'миллилитры'), ('шт', 'штуки');

INSERT INTO order_statuses(code, name, sort_order) VALUES
 ('accepted', 'Принят', 1), ('preparing', 'Готовится', 2),
 ('issued', 'Выдан', 3), ('cancelled', 'Отменён', 4);

INSERT INTO order_status_transitions(from_status, to_status) VALUES
 ('accepted', 'preparing'), ('accepted', 'cancelled'),
 ('preparing', 'issued'),   ('preparing', 'cancelled');

-- =====================================================================
--  ПРЕДСТАВЛЕНИЯ
-- =====================================================================

-- Пользователи с полным именем и названием роли
CREATE OR REPLACE VIEW v_users AS
    SELECT u.id, u.login, u.password_hash, u.salt,
           u.last_name, u.first_name, u.middle_name,
           concat_ws(' ', u.last_name, u.first_name, u.middle_name)::VARCHAR AS full_name,
           u.phone, u.role, r.name AS role_name, r.sort_order AS role_order,
           u.is_active, u.created_at
    FROM users u JOIN roles r ON r.code = u.role;

-- Заказы с вычисляемой суммой и названием статуса
CREATE OR REPLACE VIEW v_orders AS
    SELECT o.id, o.client_id, o.cashier_id, o.status, s.name AS status_name,
           o.created_at, o.issued_at, o.comment,
           COALESCE((SELECT SUM(oi.quantity * oi.price)
                       FROM order_items oi WHERE oi.order_id = o.id), 0)::NUMERIC(10,2) AS total
    FROM orders o JOIN order_statuses s ON s.code = o.status;

-- Отзывы вместе с автором (автор определяется через заказ)
CREATE OR REPLACE VIEW v_reviews AS
    SELECT r.id, r.order_id, o.client_id, r.rating, r.text, r.is_published, r.created_at
    FROM reviews r JOIN orders o ON o.id = r.order_id;

-- Продукты с низким остатком
CREATE OR REPLACE VIEW v_low_stock AS
    SELECT id, name, unit, stock, min_stock
    FROM products
    WHERE stock <= min_stock;

-- =====================================================================
--  ФУНКЦИИ-ПОМОЩНИКИ
-- =====================================================================

-- Объём продукта, «зарезервированный» активными (не выданными и не
-- отменёнными) заказами
CREATE OR REPLACE FUNCTION fn_product_reserved(p_product INTEGER)
RETURNS NUMERIC LANGUAGE sql STABLE AS $$
    SELECT COALESCE(SUM(oi.quantity * r.quantity), 0)
    FROM order_items oi
    JOIN orders  o ON o.id = oi.order_id
    JOIN recipes r ON r.menu_item_id = oi.menu_item_id
    WHERE r.product_id = p_product
      AND o.status IN ('accepted', 'preparing');
$$;

-- Сколько порций позиции меню можно приготовить из свободных остатков
CREATE OR REPLACE FUNCTION fn_item_portions_left(p_item INTEGER)
RETURNS INTEGER LANGUAGE sql STABLE AS $$
    SELECT COALESCE(MIN(FLOOR((p.stock - fn_product_reserved(p.id)) / r.quantity))::INTEGER, 999)
    FROM recipes r JOIN products p ON p.id = r.product_id
    WHERE r.menu_item_id = p_item;
$$;

-- Меню с количеством доступных порций
CREATE OR REPLACE VIEW v_menu AS
    SELECT m.id, m.name, m.description, m.portion, m.price, m.is_available,
           c.id AS category_id, c.name AS category, c.icon, c.color, c.sort_order,
           fn_item_portions_left(m.id) AS portions_left
    FROM menu_items m
    JOIN categories c ON c.id = m.category_id;

-- =====================================================================
--  ТРИГГЕРЫ ЦЕЛОСТНОСТИ
-- =====================================================================

-- T1. Перед добавлением позиции в заказ: проверка доступности позиции,
--     фиксация цены и проверка наличия продуктов на складе
CREATE OR REPLACE FUNCTION trg_order_item_before_insert()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
    v_item   menu_items%ROWTYPE;
    v_status VARCHAR;
    rec      RECORD;
BEGIN
    SELECT status INTO v_status FROM orders WHERE id = NEW.order_id;
    IF v_status IS DISTINCT FROM 'accepted' THEN
        RAISE EXCEPTION 'Нельзя изменять состав заказа в статусе «%»', v_status;
    END IF;

    SELECT * INTO v_item FROM menu_items WHERE id = NEW.menu_item_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Позиция меню №% не найдена', NEW.menu_item_id;
    END IF;
    IF NOT v_item.is_available THEN
        RAISE EXCEPTION 'Позиция «%» сейчас недоступна для заказа', v_item.name;
    END IF;
    NEW.price := v_item.price;          -- цена на момент продажи

    FOR rec IN
        SELECT p.name, p.unit, p.stock, r.quantity * NEW.quantity AS need,
               fn_product_reserved(p.id) AS reserved
        FROM recipes r JOIN products p ON p.id = r.product_id
        WHERE r.menu_item_id = NEW.menu_item_id
    LOOP
        IF rec.reserved + rec.need > rec.stock THEN
            RAISE EXCEPTION 'Недостаточно продукта «%» для позиции «%» (нужно % %, доступно % %)',
                rec.name, v_item.name, trim_scale(rec.need), rec.unit,
                trim_scale(GREATEST(rec.stock - rec.reserved, 0)), rec.unit;
        END IF;
    END LOOP;
    RETURN NEW;
END $$;

CREATE TRIGGER order_item_before_insert
    BEFORE INSERT ON order_items
    FOR EACH ROW EXECUTE FUNCTION trg_order_item_before_insert();

-- T2. Контроль смены статуса заказа (по справочнику переходов)
--     и списание продуктов при выдаче
CREATE OR REPLACE FUNCTION trg_order_status_change()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
    rec RECORD;
BEGIN
    IF NEW.status = OLD.status THEN
        RETURN NEW;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM order_status_transitions
                    WHERE from_status = OLD.status AND to_status = NEW.status) THEN
        RAISE EXCEPTION 'Недопустимая смена статуса заказа: «%» → «%»',
            (SELECT name FROM order_statuses WHERE code = OLD.status),
            COALESCE((SELECT name FROM order_statuses WHERE code = NEW.status), NEW.status);
    END IF;

    IF NEW.status = 'issued' THEN
        -- списание продуктов по технологическим картам
        FOR rec IN
            SELECT r.product_id, p.name, p.stock, SUM(oi.quantity * r.quantity) AS used
            FROM order_items oi
            JOIN recipes  r ON r.menu_item_id = oi.menu_item_id
            JOIN products p ON p.id = r.product_id
            WHERE oi.order_id = NEW.id
            GROUP BY r.product_id, p.name, p.stock
        LOOP
            IF rec.stock < rec.used THEN
                RAISE EXCEPTION 'На складе не хватает продукта «%» для выдачи заказа №%', rec.name, NEW.id;
            END IF;
            UPDATE products SET stock = stock - rec.used WHERE id = rec.product_id;
        END LOOP;
        NEW.issued_at := now();
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER order_status_change
    BEFORE UPDATE OF status ON orders
    FOR EACH ROW EXECUTE FUNCTION trg_order_status_change();

-- T3. Отзыв можно оставить только на выданный заказ
CREATE OR REPLACE FUNCTION trg_review_before_insert()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
    v_status VARCHAR;
BEGIN
    SELECT status INTO v_status FROM orders WHERE id = NEW.order_id;
    IF v_status IS DISTINCT FROM 'issued' THEN
        RAISE EXCEPTION 'Отзыв можно оставить только после выдачи заказа';
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER review_before_insert
    BEFORE INSERT ON reviews
    FOR EACH ROW EXECUTE FUNCTION trg_review_before_insert();

-- T4. В системе всегда должен оставаться хотя бы один активный администратор
CREATE OR REPLACE FUNCTION trg_keep_last_admin()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.role = 'admin' AND OLD.is_active AND
       (TG_OP = 'DELETE' OR NEW.role <> 'admin' OR NOT NEW.is_active) THEN
        IF (SELECT COUNT(*) FROM users
             WHERE role = 'admin' AND is_active AND id <> OLD.id) = 0 THEN
            RAISE EXCEPTION 'Нельзя удалить или отключить последнего администратора';
        END IF;
    END IF;
    RETURN COALESCE(NEW, OLD);
END $$;

CREATE TRIGGER keep_last_admin
    BEFORE UPDATE OR DELETE ON users
    FOR EACH ROW EXECUTE FUNCTION trg_keep_last_admin();

-- =====================================================================
--  ХРАНИМЫЕ ФУНКЦИИ И ПРОЦЕДУРЫ
-- =====================================================================

-- Оформление заказа одной транзакцией.
-- p_items: JSON-массив вида [{"item": 1, "qty": 2}, ...]
-- Одинаковые позиции суммируются в одну строку состава заказа.
CREATE OR REPLACE FUNCTION fn_create_order(p_client INTEGER, p_items JSONB, p_comment VARCHAR DEFAULT NULL)
RETURNS INTEGER LANGUAGE plpgsql AS $$
DECLARE
    v_order INTEGER;
BEGIN
    IF p_items IS NULL OR jsonb_typeof(p_items) <> 'array' OR jsonb_array_length(p_items) = 0 THEN
        RAISE EXCEPTION 'Корзина пуста';
    END IF;
    INSERT INTO orders(client_id, comment) VALUES (p_client, NULLIF(trim(p_comment), ''))
        RETURNING id INTO v_order;
    INSERT INTO order_items(order_id, menu_item_id, quantity)
    SELECT v_order, (el->>'item')::INTEGER, SUM((el->>'qty')::INTEGER)
    FROM jsonb_array_elements(p_items) el
    GROUP BY (el->>'item')::INTEGER;
    RETURN v_order;
END $$;

-- Отзыв клиента на свой заказ
CREATE OR REPLACE FUNCTION fn_add_review(p_order INTEGER, p_client INTEGER, p_rating INTEGER, p_text TEXT)
RETURNS INTEGER LANGUAGE plpgsql AS $$
DECLARE
    v_id INTEGER;
BEGIN
    IF NOT EXISTS (SELECT 1 FROM orders WHERE id = p_order AND client_id = p_client) THEN
        RAISE EXCEPTION 'Отзыв можно оставить только на собственный заказ';
    END IF;
    IF EXISTS (SELECT 1 FROM reviews WHERE order_id = p_order) THEN
        RAISE EXCEPTION 'На этот заказ отзыв уже оставлен';
    END IF;
    INSERT INTO reviews(order_id, rating, text)
    VALUES (p_order, p_rating, NULLIF(trim(p_text), ''))
    RETURNING id INTO v_id;
    RETURN v_id;
END $$;

-- Смена статуса заказа кассиром
CREATE OR REPLACE PROCEDURE sp_set_order_status(p_order INTEGER, p_status VARCHAR, p_cashier INTEGER)
LANGUAGE plpgsql AS $$
BEGIN
    UPDATE orders
       SET status = p_status,
           cashier_id = COALESCE(cashier_id, p_cashier)
     WHERE id = p_order;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Заказ №% не найден', p_order;
    END IF;
END $$;

-- Корректировка остатка продукта (приход / ручное списание)
CREATE OR REPLACE PROCEDURE sp_adjust_stock(p_product INTEGER, p_delta NUMERIC)
LANGUAGE plpgsql AS $$
DECLARE
    v_stock NUMERIC;
BEGIN
    SELECT stock INTO v_stock FROM products WHERE id = p_product FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Продукт не найден (возможно, он был удалён)';
    END IF;
    IF v_stock + p_delta < 0 THEN
        RAISE EXCEPTION 'Остаток не может стать отрицательным (сейчас %, изменение %)', trim_scale(v_stock), trim_scale(p_delta);
    END IF;
    UPDATE products SET stock = stock + p_delta WHERE id = p_product;
END $$;

-- ---------------------------------------------------------------------
-- Отчёты (запросы с параметрами «с – по»)
-- ---------------------------------------------------------------------

-- Выручка по дням за период (учитываются только выданные заказы)
CREATE OR REPLACE FUNCTION fn_report_revenue(p_from DATE, p_to DATE)
RETURNS TABLE(day DATE, orders_count BIGINT, revenue NUMERIC, avg_check NUMERIC)
LANGUAGE sql STABLE AS $$
    SELECT d::DATE,
           COUNT(o.id),
           COALESCE(SUM(o.total), 0),
           COALESCE(ROUND(AVG(o.total), 2), 0)
    FROM generate_series(p_from, p_to, INTERVAL '1 day') d
    LEFT JOIN v_orders o ON o.created_at::DATE = d::DATE AND o.status = 'issued'
    GROUP BY d
    ORDER BY d;
$$;

-- Популярность позиций меню за период
CREATE OR REPLACE FUNCTION fn_report_popular(p_from DATE, p_to DATE)
RETURNS TABLE(item_name VARCHAR, category VARCHAR, qty BIGINT, revenue NUMERIC)
LANGUAGE sql STABLE AS $$
    SELECT m.name, c.name, SUM(oi.quantity)::BIGINT, SUM(oi.quantity * oi.price)
    FROM order_items oi
    JOIN orders o     ON o.id = oi.order_id
    JOIN menu_items m ON m.id = oi.menu_item_id
    JOIN categories c ON c.id = m.category_id
    WHERE o.status = 'issued' AND o.created_at::DATE BETWEEN p_from AND p_to
    GROUP BY m.name, c.name
    ORDER BY 3 DESC, 4 DESC;
$$;

-- Расход продуктов за период и текущие остатки
CREATE OR REPLACE FUNCTION fn_report_consumption(p_from DATE, p_to DATE)
RETURNS TABLE(product VARCHAR, unit VARCHAR, used NUMERIC, stock NUMERIC, min_stock NUMERIC)
LANGUAGE sql STABLE AS $$
    SELECT p.name, p.unit,
           COALESCE((SELECT SUM(oi.quantity * r.quantity)
                       FROM order_items oi
                       JOIN orders o  ON o.id = oi.order_id
                       JOIN recipes r ON r.menu_item_id = oi.menu_item_id
                      WHERE r.product_id = p.id AND o.status = 'issued'
                        AND o.issued_at::DATE BETWEEN p_from AND p_to), 0),
           p.stock, p.min_stock
    FROM products p
    ORDER BY 3 DESC, 1;
$$;

-- Отзывы гостей за период: распределение оценок
CREATE OR REPLACE FUNCTION fn_report_reviews(p_from DATE, p_to DATE)
RETURNS TABLE(rating SMALLINT, reviews_count BIGINT)
LANGUAGE sql STABLE AS $$
    SELECT g::SMALLINT, COUNT(r.id)
    FROM generate_series(1, 5) g
    LEFT JOIN reviews r ON r.rating = g AND r.created_at::DATE BETWEEN p_from AND p_to
    GROUP BY g ORDER BY g DESC;
$$;
