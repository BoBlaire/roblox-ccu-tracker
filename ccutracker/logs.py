"""Logging: console, rotating files, and warnings/errors copied into the database
so the GUI's health panel can show them."""

from __future__ import annotations

import logging
import logging.handlers
import sqlite3
import threading
import time

from .config import Config
from . import db

_FMT = "%(asctime)s %(levelname)-7s %(name)-10s %(message)s"


class DbHandler(logging.Handler):
    def __init__(self, path):
        super().__init__(level=logging.WARNING)
        self._path = path
        self._lock = threading.Lock()
        self._conn: sqlite3.Connection | None = None

    def emit(self, record: logging.LogRecord) -> None:
        try:
            with self._lock:
                if self._conn is None:
                    self._conn = db.connect(self._path)
                self._conn.execute(
                    "INSERT INTO logs(ts, level, logger, message) VALUES (?, ?, ?, ?)",
                    (int(record.created), record.levelname, record.name,
                     self.format(record)[:2000]),
                )
        except Exception:  # logging must never crash the tracker
            pass

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None
        super().close()


def setup_logging(cfg: Config, name: str = "tracker", to_db: bool = True,
                  console: bool = True) -> logging.Logger:
    cfg.ensure_dirs()
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    for h in list(root.handlers):
        root.removeHandler(h)
        h.close()
    fh = logging.handlers.RotatingFileHandler(
        cfg.log_dir / f"{name}.log", maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8")
    fh.setFormatter(logging.Formatter(_FMT))
    root.addHandler(fh)
    if console:
        ch = logging.StreamHandler()
        ch.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(name)-10s %(message)s",
                                          "%H:%M:%S"))
        root.addHandler(ch)
    if to_db and cfg.db_path.exists():
        dbh = DbHandler(cfg.db_path)
        dbh.setFormatter(logging.Formatter("%(message)s"))
        root.addHandler(dbh)
    logging.Formatter.converter = time.localtime
    return logging.getLogger(name)
