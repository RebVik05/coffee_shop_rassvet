"""Слой доступа к базе данных PostgreSQL (psycopg2)."""
import os
from contextlib import contextmanager

import re

import psycopg2
from psycopg2 import sql

from .config import SQL_DIR


class DbError(Exception):
    """Ошибка БД с понятным пользователю текстом."""


# Защита от SQL-инъекций:
#  * все запросы приложения параметризованы — значения передаются драйверу отдельно
#    от текста запроса (cur.execute(sql, params)), и PostgreSQL никогда не исполняет их как код;
#  * единственный идентификатор, который вводит пользователь (имя базы), проверяется
#    по белому списку символов и подставляется через psycopg2.sql.Identifier;
#  * в поиске (ILIKE) экранируются спецсимволы шаблона % и _.
DBNAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,62}$")


def check_dbname(name):
    if not DBNAME_RE.match(name or ""):
        raise DbError("Имя базы данных может содержать только латинские буквы, цифры и «_» "
                      "и должно начинаться с буквы")
    return name


def friendly_error(exc):
    """Достаёт из исключения PostgreSQL человекочитаемое сообщение."""
    diag = getattr(exc, "diag", None)
    msg = getattr(diag, "message_primary", None) if diag is not None else None
    if not msg:
        try:
            msg = str(exc).strip().split("\n")[0]
        except Exception:
            msg = "Ошибка базы данных"
    if "duplicate key" in msg or "повторяющееся значение ключа" in msg:
        return "Запись с такими данными уже существует"
    if "violates foreign key" in msg or "нарушает ограничение внешнего ключа" in msg:
        return "Запись используется в других данных и не может быть удалена"
    if "violates check constraint" in msg or "нарушает ограничение-проверку" in msg:
        return "Значение не прошло проверку ограничений базы данных"
    return msg


class Database:
    def __init__(self, cfg):
        self.cfg = cfg
        self.conn = None

    # ------------------------------------------------------------ подключение
    def _connect(self, dbname):
        try:
            return psycopg2.connect(
                host=self.cfg["host"], port=int(self.cfg["port"]),
                user=self.cfg["user"], password=self.cfg["password"],
                dbname=dbname, connect_timeout=5, client_encoding="UTF8",
            )
        except UnicodeDecodeError:
            # На русской Windows сервер присылает текст ошибки в cp1251, и psycopg2
            # не может его раскодировать. Выясняем причину: пробуем служебную базу postgres.
            if dbname != "postgres":
                try:
                    probe = self._connect("postgres")
                except DbError:
                    raise
                probe.close()
                # к серверу подключиться можно — значит, нет именно нашей базы
                raise LookupError(dbname)
            raise DbError("Не удалось подключиться к серверу PostgreSQL. "
                          "Проверьте пароль пользователя и что служба PostgreSQL запущена.")
        except psycopg2.OperationalError as e:
            text = str(e)
            if "does not exist" in text or "не существует" in text:
                raise LookupError(text)
            if "password" in text or "парол" in text:
                raise DbError("Неверное имя пользователя или пароль PostgreSQL")
            raise DbError("Не удалось подключиться к серверу PostgreSQL ({}:{}).\n{}".format(
                self.cfg["host"], self.cfg["port"], text.strip().split("\n")[0]))

    def connect(self, auto_create=True, progress=None):
        """Подключается к БД; при необходимости создаёт её и наполняет данными.

        Возвращает True, если база была создана заново.
        """
        created = False
        dbname = check_dbname(self.cfg["dbname"])
        try:
            self.conn = self._connect(dbname)
        except LookupError:
            if not auto_create:
                raise DbError("База данных «{}» не найдена".format(dbname))
            if progress:
                progress("Создание базы данных «{}»…".format(dbname))
            admin = self._connect("postgres")
            admin.autocommit = True
            with admin.cursor() as cur:
                # имя базы подставляется как идентификатор (sql.Identifier), а не склейкой строк
                cur.execute(sql.SQL("CREATE DATABASE {} ENCODING 'UTF8'").format(sql.Identifier(dbname)))
            admin.close()
            self.conn = self._connect(dbname)
            created = True

        has_users = self.scalar("SELECT to_regclass('public.users') IS NOT NULL")
        has_roles = self.scalar("SELECT to_regclass('public.order_status_transitions') IS NOT NULL")
        if has_users and not has_roles:
            self.close()
            raise DbError("База «{}» создана старой версией программы (до нормализации таблиц). "
                          "Укажите другое имя базы — новая будет создана автоматически — "
                          "или удалите старую базу в pgAdmin.".format(dbname))
        if not has_users:
            if not auto_create:
                raise DbError("В базе нет таблиц приложения")
            self.init_schema(progress)
            created = True
        return created

    def init_schema(self, progress=None):
        """Создаёт таблицы, триггеры, функции и заполняет демо-данными."""
        for name, title in (("schema.sql", "Создание таблиц и триггеров…"),
                            ("seed.sql", "Заполнение демонстрационными данными…")):
            if progress:
                progress(title)
            with open(os.path.join(SQL_DIR, name), encoding="utf-8") as f:
                sql = f.read()
            try:
                with self.conn.cursor() as cur:
                    cur.execute(sql)
                self.conn.commit()
            except psycopg2.Error as e:
                self._rollback()
                raise DbError("Ошибка выполнения {}: {}".format(name, friendly_error(e)))

    def close(self):
        if self.conn is not None:
            try:
                self.conn.close()
            except Exception:
                pass
            self.conn = None

    # ------------------------------------------------------------ запросы
    def _ensure(self):
        if self.conn is None or self.conn.closed:
            self.conn = None
            try:
                self.conn = self._connect(self.cfg["dbname"])
            except LookupError:
                raise DbError("База данных «{}» не найдена на сервере".format(self.cfg["dbname"]))

    def _rollback(self):
        try:
            if self.conn is not None and not self.conn.closed:
                self.conn.rollback()
        except Exception:
            pass

    def _fail(self, e):
        """Откат и понятная ошибка; при потере связи соединение будет открыто заново."""
        self._rollback()
        if isinstance(e, (psycopg2.OperationalError, psycopg2.InterfaceError)) or \
                (self.conn is not None and self.conn.closed):
            self.close()
            return DbError("Нет связи с сервером базы данных. Проверьте, что PostgreSQL запущен, "
                           "и повторите действие.")
        return DbError(friendly_error(e))

    def query(self, sql, params=None):
        """SELECT → список словарей."""
        self._ensure()
        try:
            with self.conn.cursor() as cur:
                cur.execute(sql, params)
                cols = [d[0] for d in cur.description] if cur.description else []
                rows = [dict(zip(cols, r)) for r in cur.fetchall()] if cols else []
            self.conn.commit()
            return rows
        except psycopg2.Error as e:
            raise self._fail(e)
        except ValueError:
            # например, символ \x00 в тексте — драйвер отклоняет его до отправки на сервер
            self._rollback()
            raise DbError("Введённые данные содержат недопустимые символы")

    def one(self, sql, params=None):
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def scalar(self, sql, params=None):
        self._ensure()
        try:
            with self.conn.cursor() as cur:
                cur.execute(sql, params)
                row = cur.fetchone()
            self.conn.commit()
            return row[0] if row else None
        except psycopg2.Error as e:
            raise self._fail(e)
        except ValueError:
            # например, символ \x00 в тексте — драйвер отклоняет его до отправки на сервер
            self._rollback()
            raise DbError("Введённые данные содержат недопустимые символы")

    def execute(self, sql, params=None):
        """INSERT/UPDATE/DELETE/CALL. Возвращает число затронутых строк."""
        self._ensure()
        try:
            with self.conn.cursor() as cur:
                cur.execute(sql, params)
                count = cur.rowcount
            self.conn.commit()
            return count
        except psycopg2.Error as e:
            raise self._fail(e)
        except ValueError:
            # например, символ \x00 в тексте — драйвер отклоняет его до отправки на сервер
            self._rollback()
            raise DbError("Введённые данные содержат недопустимые символы")

    @contextmanager
    def transaction(self):
        """Несколько команд в одной транзакции: with db.transaction() as cur: ..."""
        self._ensure()
        cur = self.conn.cursor()
        try:
            yield cur
            self.conn.commit()
        except psycopg2.Error as e:
            raise self._fail(e)
        except ValueError:
            # например, символ \x00 в тексте — драйвер отклоняет его до отправки на сервер
            self._rollback()
            raise DbError("Введённые данные содержат недопустимые символы")
        except Exception:
            self._rollback()
            raise
        finally:
            try:
                cur.close()
            except Exception:
                pass
