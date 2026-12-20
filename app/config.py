"""Настройки подключения к PostgreSQL (файл config.ini рядом с main.py)."""
import configparser
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "config.ini")
SQL_DIR = os.path.join(BASE_DIR, "sql")

DEFAULTS = {
    "host": "localhost",
    "port": "5432",
    "user": "postgres",
    "password": "",
    "dbname": "rassvet",
}


def load_config():
    """Возвращает словарь настроек или None, если файла ещё нет."""
    if not os.path.exists(CONFIG_PATH):
        return None
    parser = configparser.ConfigParser()
    parser.read(CONFIG_PATH, encoding="utf-8")
    if "database" not in parser:
        return None
    cfg = dict(DEFAULTS)
    cfg.update(parser["database"])
    return cfg


def save_config(cfg):
    parser = configparser.ConfigParser()
    parser["database"] = {k: str(cfg.get(k, DEFAULTS[k])) for k in DEFAULTS}
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        parser.write(f)
