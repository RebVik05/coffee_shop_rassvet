-- =====================================================================
--  Демонстрационные данные
--  Пароли: admin / admin123, kassir / kassir123, client / client123,
--          остальные клиенты — 12345
-- =====================================================================

-- Пользователи
INSERT INTO users(login, salt, password_hash, last_name, first_name, middle_name, phone, role) VALUES
 ('admin',  'a1f3', encode(sha256(convert_to('a1f3' || 'admin123',  'UTF8')), 'hex'), 'Ребров', 'Виктор', 'Сергеевич', '+7 912 000-00-01', 'admin'),
 ('kassir', 'b7c2', encode(sha256(convert_to('b7c2' || 'kassir123', 'UTF8')), 'hex'), 'Смирнова', 'Алина', 'Олеговна', '+7 912 000-00-02', 'cashier'),
 ('kassir2','c9d4', encode(sha256(convert_to('c9d4' || '12345',     'UTF8')), 'hex'), 'Петров', 'Денис', 'Андреевич', '+7 912 000-00-03', 'cashier'),
 ('client', 'd2e8', encode(sha256(convert_to('d2e8' || 'client123', 'UTF8')), 'hex'), 'Иванова', 'Мария', 'Петровна', '+7 922 111-22-33', 'client'),
 ('anna',   'e5f1', encode(sha256(convert_to('e5f1' || '12345',     'UTF8')), 'hex'), 'Кузнецова', 'Анна', 'Игоревна', '+7 922 222-33-44', 'client'),
 ('oleg',   'f3a6', encode(sha256(convert_to('f3a6' || '12345',     'UTF8')), 'hex'), 'Морозов', 'Олег', 'Викторович', '+7 922 333-44-55', 'client'),
 ('dasha',  'a8b3', encode(sha256(convert_to('a8b3' || '12345',     'UTF8')), 'hex'), 'Волкова', 'Дарья', 'Сергеевна', '+7 922 444-55-66', 'client'),
 ('ilya',   'c4d7', encode(sha256(convert_to('c4d7' || '12345',     'UTF8')), 'hex'), 'Лебедев', 'Илья', 'Романович', '+7 922 555-66-77', 'client');

-- Категории
INSERT INTO categories(name, icon, color, sort_order) VALUES
 ('Кофе',              'fa5s.coffee',        '#B5652B', 1),
 ('Авторские напитки', 'fa5s.glass-martini-alt', '#8E5BB5', 2),
 ('Чай',               'fa5s.leaf',          '#4C9A6A', 3),
 ('Десерты',           'fa5s.birthday-cake', '#D4607A', 4),
 ('Выпечка',           'fa5s.bread-slice',   '#D19A3A', 5);

-- Продукты (начальный запас с избытком — для генерации истории продаж)
INSERT INTO products(name, unit, stock, min_stock) VALUES
 ('Кофейное зерно',     'г',  100000, 1000),
 ('Молоко',             'мл', 500000, 5000),
 ('Сливки 10%',         'мл', 100000, 1000),
 ('Сироп ванильный',    'мл',  50000,  300),
 ('Сироп карамельный',  'мл',  50000,  300),
 ('Шоколад',            'г',   50000,  500),
 ('Чай чёрный',         'г',   20000,  200),
 ('Чай зелёный',        'г',   20000,  200),
 ('Матча',              'г',   10000,  100),
 ('Апельсиновый сок',   'мл', 100000, 2000),
 ('Лёд',                'г',  200000, 2000),
 ('Стакан',             'шт',  20000,  200),
 ('Круассан',           'шт',   5000,   10),
 ('Чизкейк',            'шт',   5000,    6),
 ('Маффин',             'шт',   5000,    8),
 ('Тирамису',           'шт',   5000,    5);

-- Позиции меню
INSERT INTO menu_items(category_id, name, description, portion, price) VALUES
 (1, 'Эспрессо',        'Классический крепкий эспрессо из свежеобжаренного зерна', '40 мл',  140),
 (1, 'Американо',       'Эспрессо, разбавленный горячей водой',                    '300 мл', 170),
 (1, 'Капучино',        'Эспрессо с нежной молочной пеной',                         '300 мл', 230),
 (1, 'Латте',           'Эспрессо и много вспененного молока',                      '400 мл', 260),
 (1, 'Флэт уайт',       'Двойной эспрессо с бархатистым молоком',                   '250 мл', 250),
 (1, 'Раф ванильный',   'Эспрессо, сливки и ванильный сироп',                       '300 мл', 290),
 (2, 'Карамельный латте','Латте с карамельным сиропом',                            '400 мл', 300),
 (2, 'Бамбл',           'Эспрессо на апельсиновом соке со льдом',                   '350 мл', 310),
 (2, 'Матча латте',     'Японский чай матча с молоком',                             '350 мл', 320),
 (2, 'Горячий шоколад', 'Густой бельгийский шоколад на молоке',                     '300 мл', 280),
 (3, 'Чёрный чай',      'Цейлонский чай, заваренный в чайнике',                     '500 мл', 190),
 (3, 'Зелёный чай',     'Китайский зелёный чай Сенча',                              '500 мл', 190),
 (4, 'Чизкейк Нью-Йорк','Сливочный чизкейк на песочной основе',                     '120 г',  280),
 (4, 'Тирамису',        'Итальянский десерт с маскарпоне и кофе',                   '130 г',  310),
 (5, 'Круассан',        'Слоёный французский круассан на сливочном масле',          '70 г',   150),
 (5, 'Маффин шоколадный','Шоколадный маффин с тёмным шоколадом',                    '90 г',   160);

-- Технологические карты
INSERT INTO recipes(menu_item_id, product_id, quantity) VALUES
 (1, 1, 9),                                           -- Эспрессо
 (2, 1, 9),  (2, 12, 1),                              -- Американо
 (3, 1, 9),  (3, 2, 180), (3, 12, 1),                 -- Капучино
 (4, 1, 9),  (4, 2, 250), (4, 12, 1),                 -- Латте
 (5, 1, 18), (5, 2, 150), (5, 12, 1),                 -- Флэт уайт
 (6, 1, 9),  (6, 3, 150), (6, 4, 20), (6, 12, 1),     -- Раф
 (7, 1, 9),  (7, 2, 250), (7, 5, 20), (7, 12, 1),     -- Карамельный латте
 (8, 1, 9),  (8, 10, 150), (8, 11, 100), (8, 12, 1),  -- Бамбл
 (9, 9, 4),  (9, 2, 250), (9, 12, 1),                 -- Матча латте
 (10, 6, 40), (10, 2, 220), (10, 12, 1),              -- Горячий шоколад
 (11, 7, 6), (11, 12, 1),                             -- Чёрный чай
 (12, 8, 6), (12, 12, 1),                             -- Зелёный чай
 (13, 14, 1),                                         -- Чизкейк
 (14, 16, 1),                                         -- Тирамису
 (15, 13, 1),                                         -- Круассан
 (16, 15, 1);                                         -- Маффин

-- ---------------------------------------------------------------------
-- История продаж за последние 45 дней (генерируется через те же
-- функции и триггеры, что и в рабочем режиме)
-- ---------------------------------------------------------------------
DO $$
DECLARE
    d        INTEGER;
    n        INTEGER;
    i        INTEGER;
    k        INTEGER;
    v_order  INTEGER;
    v_items  JSONB;
    v_client INTEGER;
    v_time   TIMESTAMP;
    v_rating INTEGER;
    v_texts  TEXT[] := ARRAY[
        'Очень вкусный капучино, спасибо!', 'Быстро приготовили, всё горячее',
        'Немного долго ждали заказ', 'Лучший раф в городе', 'Десерт свежий, рекомендую',
        'Нормально, но хотелось бы побольше пены', 'Приятный персонал и уютно',
        'Кофе был слегка горьковат', 'Всё отлично, приду ещё', 'Отличный бамбл, освежает'];
BEGIN
    PERFORM setseed(0.42);
    FOR d IN REVERSE 45..1 LOOP
        n := 8 + floor(random() * 10)::INT + CASE WHEN extract(isodow FROM current_date - d) >= 6 THEN 6 ELSE 0 END;
        FOR i IN 1..n LOOP
            v_client := 4 + floor(random() * 5)::INT;            -- клиенты с id 4..8
            v_items := '[]'::JSONB;
            FOR k IN 1..(1 + floor(random() * 3)::INT) LOOP
                v_items := v_items || jsonb_build_object(
                    'item', CASE WHEN random() < 0.55 THEN 1 + floor(random() * 6)::INT
                                 ELSE 1 + floor(random() * 16)::INT END,
                    'qty', CASE WHEN random() < 0.85 THEN 1 ELSE 2 END);
            END LOOP;
            v_order := fn_create_order(v_client, v_items);
            v_time := (current_date - d) + TIME '08:00' + (random() * INTERVAL '13 hours');

            IF random() < 0.04 THEN
                CALL sp_set_order_status(v_order, 'cancelled', 2 + floor(random() * 2)::INT);
            ELSE
                CALL sp_set_order_status(v_order, 'preparing', 2 + floor(random() * 2)::INT);
                CALL sp_set_order_status(v_order, 'issued', NULL);
            END IF;
            UPDATE orders SET created_at = v_time,
                              issued_at  = CASE WHEN status = 'issued'
                                                THEN v_time + (3 + random() * 9) * INTERVAL '1 minute' END
             WHERE id = v_order;

            -- часть гостей оставляет отзывы
            IF random() < 0.18 AND (SELECT status FROM orders WHERE id = v_order) = 'issued' THEN
                v_rating := CASE WHEN random() < 0.55 THEN 5 WHEN random() < 0.6 THEN 4
                                 WHEN random() < 0.6 THEN 3 ELSE 2 END;
                INSERT INTO reviews(order_id, rating, text, is_published, created_at)
                VALUES (v_order, v_rating,
                        v_texts[1 + floor(random() * array_length(v_texts, 1))::INT],
                        random() < 0.8, v_time + INTERVAL '30 minutes');
            END IF;
        END LOOP;
    END LOOP;
END $$;

-- Текущие остатки на складе (часть продуктов — ниже минимума для демонстрации)
UPDATE products SET stock = v.stock
FROM (VALUES
  ('Кофейное зерно', 4200), ('Молоко', 18000), ('Сливки 10%', 2400),
  ('Сироп ванильный', 650), ('Сироп карамельный', 240), ('Шоколад', 1300),
  ('Чай чёрный', 480), ('Чай зелёный', 150), ('Матча', 180),
  ('Апельсиновый сок', 3500), ('Лёд', 6000), ('Стакан', 420),
  ('Круассан', 14), ('Чизкейк', 4), ('Маффин', 11), ('Тирамису', 7)
) AS v(name, stock)
WHERE products.name = v.name;

-- Заказы на сегодня — для очереди кассира
DO $$
DECLARE
    v_order INTEGER;
BEGIN
    v_order := fn_create_order(4, '[{"item":3,"qty":1},{"item":15,"qty":1}]', 'Без сахара');
    v_order := fn_create_order(5, '[{"item":6,"qty":2}]');
    CALL sp_set_order_status(v_order, 'preparing', 2);
    v_order := fn_create_order(6, '[{"item":8,"qty":1},{"item":13,"qty":1}]');
    v_order := fn_create_order(7, '[{"item":9,"qty":1}]');
    CALL sp_set_order_status(v_order, 'preparing', 2);
    v_order := fn_create_order(4, '[{"item":4,"qty":1}]');
    CALL sp_set_order_status(v_order, 'preparing', 2);
    CALL sp_set_order_status(v_order, 'issued', 2);
END $$;
