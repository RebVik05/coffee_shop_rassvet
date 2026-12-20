"""Модульные тесты бизнес-логики и служебных функций (без подключения к БД и GUI)."""
import unittest

from app.db import check_dbname, DbError, friendly_error
from app.services import _clean_user, _like, hash_password


class TestHashPassword(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(hash_password("a1f3", "admin123"), hash_password("a1f3", "admin123"))

    def test_length(self):
        self.assertEqual(len(hash_password("a1f3", "admin123")), 64)

    def test_different_salt(self):
        self.assertNotEqual(hash_password("a1f3", "admin123"), hash_password("b7c2", "admin123"))

    def test_different_password(self):
        self.assertNotEqual(hash_password("a1f3", "admin123"), hash_password("a1f3", "admin124"))


class TestCleanUser(unittest.TestCase):
    def _valid(self, **kw):
        data = {"login": "client", "password": "client123", "last_name": "Иванова",
                "first_name": "Мария", "middle_name": "Петровна", "phone": "+7 922 111-22-33"}
        data.update(kw)
        return data

    def test_valid(self):
        data = _clean_user(self._valid(), required_password=True)
        self.assertEqual(data["login"], "client")
        self.assertEqual(data["phone"], "+7 922 111-22-33")

    def test_login_short(self):
        with self.assertRaises(DbError):
            _clean_user(self._valid(login="ab"), required_password=True)

    def test_login_spaces(self):
        with self.assertRaises(DbError):
            _clean_user(self._valid(login="my login"), required_password=True)

    def test_login_too_long(self):
        with self.assertRaises(DbError):
            _clean_user(self._valid(login="a" * 51), required_password=True)

    def test_empty_last_name(self):
        with self.assertRaises(DbError):
            _clean_user(self._valid(last_name=""), required_password=True)

    def test_empty_first_name(self):
        with self.assertRaises(DbError):
            _clean_user(self._valid(first_name=""), required_password=True)

    def test_password_empty_required(self):
        with self.assertRaises(DbError):
            _clean_user(self._valid(password=""), required_password=True)

    def test_password_short(self):
        with self.assertRaises(DbError):
            _clean_user(self._valid(password="1234"), required_password=True)

    def test_password_optional_on_update(self):
        data = _clean_user(self._valid(password=""), required_password=False)
        self.assertEqual(data["password"], "")

    def test_trim_spaces(self):
        data = _clean_user(self._valid(last_name="  Иванова  ", first_name="  Мария  "),
                           required_password=True)
        self.assertEqual(data["last_name"], "Иванова")
        self.assertEqual(data["first_name"], "Мария")

    def test_empty_middle_name_becomes_none(self):
        data = _clean_user(self._valid(middle_name=""), required_password=True)
        self.assertIsNone(data["middle_name"])

    def test_empty_phone_becomes_none(self):
        data = _clean_user(self._valid(phone=""), required_password=True)
        self.assertIsNone(data["phone"])


class TestCheckDbname(unittest.TestCase):
    def test_valid_names(self):
        for name in ("rassvet", "my_db1", "Incidents", "a" * 63):
            self.assertEqual(check_dbname(name), name)

    def test_invalid_names(self):
        for name in ("", "1db", "db-name", "db name", "db;drop", "a" * 64, None):
            with self.assertRaises(DbError):
                check_dbname(name)


class TestLike(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(_like("кофе"), "%кофе%")

    def test_escape_percent(self):
        self.assertEqual(_like("100%"), "%100\\%%")

    def test_escape_underscore(self):
        self.assertEqual(_like("a_b"), "%a\\_b%")

    def test_escape_backslash(self):
        self.assertEqual(_like("a\\b"), "%a\\\\b%")

    def test_empty(self):
        self.assertEqual(_like(""), "%%")
        self.assertEqual(_like(None), "%%")


class _FakeDiag:
    def __init__(self, msg):
        self.message_primary = msg


class _FakeError(Exception):
    def __init__(self, msg):
        super().__init__(msg)
        self.diag = _FakeDiag(msg)


class TestFriendlyError(unittest.TestCase):
    def test_duplicate(self):
        self.assertEqual(friendly_error(_FakeError("duplicate key value violates unique constraint")),
                         "Запись с такими данными уже существует")

    def test_duplicate_ru(self):
        self.assertEqual(friendly_error(_FakeError("повторяющееся значение ключа")),
                         "Запись с такими данными уже существует")

    def test_foreign_key(self):
        self.assertEqual(friendly_error(_FakeError("violates foreign key constraint")),
                         "Запись используется в других данных и не может быть удалена")

    def test_check(self):
        self.assertEqual(friendly_error(_FakeError("violates check constraint")),
                         "Значение не прошло проверку ограничений базы данных")

    def test_other_message(self):
        self.assertEqual(friendly_error(_FakeError("some other error")), "some other error")


if __name__ == "__main__":
    unittest.main()