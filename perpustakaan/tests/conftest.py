"""
conftest.py - Konfigurasi pytest untuk semua test
Reset database sebelum setiap test agar hasil konsisten.
"""
import sys
import os
import sqlite3

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pytest
from database import DB_PATH, init_db


def reset_db():
    """Hapus semua tabel dan isi ulang dengan data awal."""
    if os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        conn.execute("DROP TABLE IF EXISTS loans")
        conn.execute("DROP TABLE IF EXISTS books")
        conn.execute("DROP TABLE IF EXISTS users")
        conn.commit()
        conn.close()
    init_db()


@pytest.fixture(autouse=True)
def fresh_db():
    """Fixture otomatis: reset DB sebelum setiap test function."""
    reset_db()
    yield
