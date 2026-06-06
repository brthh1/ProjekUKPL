"""
=============================================================
LOAD TESTING - Perpustakaan Digital
=============================================================
Nama        : Bertha Niken Larasati
NIM         : 123220001
Mata Kuliah : Uji Kualitas Perangkat Lunak

Metode  : Load Testing
Tools   : pytest, threading, time, Flask Test Client

Definisi:
  Load Testing → Menguji performa sistem pada beban NORMAL
                 yang diharapkan (target pengguna).

STLC (Software Testing Life Cycle):
  1. Test Planning   : menentukan threshold performa
  2. Test Design     : merancang skenario beban
  3. Test Execution  : jalankan concurrent requests
  4. Test Reporting  : catat waktu respon & success rate

Threshold yang digunakan:
  - Response time per request  ≤ 2000 ms
  - Success rate (status 200)  ≥ 95%
  - Server tidak crash (tidak ada exception tak tertangani)
=============================================================
"""

import pytest
import sys
import os
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app import app
from database import init_db


# ─────────────────────────────────────────────
# FIXTURES & HELPERS
# ─────────────────────────────────────────────

@pytest.fixture
def client():
    app.config['TESTING']          = True
    app.config['WTF_CSRF_ENABLED'] = False
    app.config['SECRET_KEY']       = 'test-secret'
    with app.test_client() as client:
        with app.app_context():
            init_db()
        yield client

def buat_client_login(role='admin'):
    """Helper: buat client Flask baru yang sudah login."""
    test_app = app.test_client()
    if role == 'admin':
        test_app.post('/login', data={'username': 'admin', 'password': 'admin123'})
    return test_app

def ukur_waktu_request(client_instance, method, url, data=None):
    """
    Helper: ukur waktu respon satu request.
    Return: (status_code, elapsed_ms)
    """
    mulai = time.perf_counter()
    if method == 'GET':
        r = client_instance.get(url)
    else:
        r = client_instance.post(url, data=data, follow_redirects=True)
    selesai = time.perf_counter()
    return r.status_code, round((selesai - mulai) * 1000, 2)

class TestLoadHalamanStatis:

    THRESHOLD_MS    = 2000   # batas waktu respon (ms)
    JUMLAH_REQUEST  = 20     # jumlah request berurutan

    def test_LOAD_01_login_page_response_time(self, client):
        """
        Load Test: GET /login sebanyak 20x berurutan.
        Setiap request harus selesai < 2000ms.
        """
        hasil = []
        for _ in range(self.JUMLAH_REQUEST):
            status, ms = ukur_waktu_request(client, 'GET', '/login')
            hasil.append({'status': status, 'ms': ms})

        gagal   = [h for h in hasil if h['status'] != 200]
        lambat  = [h for h in hasil if h['ms'] > self.THRESHOLD_MS]
        avg_ms  = sum(h['ms'] for h in hasil) / len(hasil)

        print(f"\n[LOAD-01] GET /login × {self.JUMLAH_REQUEST}")
        print(f"  Rata-rata  : {avg_ms:.1f} ms")
        print(f"  Tercepat   : {min(h['ms'] for h in hasil)} ms")
        print(f"  Terlambat  : {max(h['ms'] for h in hasil)} ms")
        print(f"  Gagal      : {len(gagal)}")
        print(f"  Melebihi threshold ({self.THRESHOLD_MS}ms): {len(lambat)}")

        assert len(gagal)  == 0, f"{len(gagal)} request gagal"
        assert len(lambat) == 0, f"{len(lambat)} request melebihi {self.THRESHOLD_MS}ms"

    def test_LOAD_02_books_page_response_time(self, client):
        """
        Load Test: GET /books (login sebagai admin) sebanyak 20x.
        Setiap request harus selesai < 2000ms.
        """
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})

        hasil = []
        for _ in range(self.JUMLAH_REQUEST):
            status, ms = ukur_waktu_request(client, 'GET', '/books')
            hasil.append({'status': status, 'ms': ms})

        avg_ms  = sum(h['ms'] for h in hasil) / len(hasil)
        lambat  = [h for h in hasil if h['ms'] > self.THRESHOLD_MS]

        print(f"\n[LOAD-02] GET /books × {self.JUMLAH_REQUEST}")
        print(f"  Rata-rata  : {avg_ms:.1f} ms")
        print(f"  Terlambat  : {max(h['ms'] for h in hasil)} ms")

        assert len(lambat) == 0, f"{len(lambat)} request melebihi {self.THRESHOLD_MS}ms"

    def test_LOAD_03_dashboard_response_time(self, client):
        """
        Load Test: GET / (dashboard) sebanyak 20x berturut-turut.
        Setiap request harus selesai < 2000ms.
        """
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})

        hasil = []
        for _ in range(self.JUMLAH_REQUEST):
            status, ms = ukur_waktu_request(client, 'GET', '/')
            hasil.append({'status': status, 'ms': ms})

        avg_ms = sum(h['ms'] for h in hasil) / len(hasil)
        lambat = [h for h in hasil if h['ms'] > self.THRESHOLD_MS]

        print(f"\n[LOAD-03] GET / (dashboard) × {self.JUMLAH_REQUEST}")
        print(f"  Rata-rata  : {avg_ms:.1f} ms")

        assert len(lambat) == 0


# ─────────────────────────────────────────────
# LOAD-02 : LOAD TESTING - OPERASI DATABASE
# Target: operasi tulis/baca stabil di bawah beban
# ─────────────────────────────────────────────

class TestLoadOperasiDatabase:

    THRESHOLD_MS = 2000

    def test_LOAD_DB_01_login_berulang(self, client):
        """
        Load Test: POST /login sebanyak 30x.
        Simulasi banyak user login dalam waktu singkat.
        """
        hasil = []
        for i in range(30):
            status, ms = ukur_waktu_request(client, 'POST', '/login', {
                'username': 'admin' if i % 2 == 0 else 'tidakada',
                'password': 'admin123' if i % 2 == 0 else 'salah'
            })
            hasil.append({'status': status, 'ms': ms})

        lambat = [h for h in hasil if h['ms'] > self.THRESHOLD_MS]
        avg_ms = sum(h['ms'] for h in hasil) / len(hasil)

        print(f"\n[LOAD-DB-01] POST /login × 30")
        print(f"  Rata-rata  : {avg_ms:.1f} ms")

        assert len(lambat) == 0, f"{len(lambat)} request lambat"

    def test_LOAD_DB_02_register_berulang(self, client):
        """
        Load Test: POST /register sebanyak 20x dengan username unik.
        Simulasi banyak registrasi sekaligus.
        """
        hasil = []
        for i in range(20):
            status, ms = ukur_waktu_request(client, 'POST', '/register', {
                'username': f'loaduser{i:03d}',
                'password': 'pass123',
                'confirm_password': 'pass123'
            })
            hasil.append({'status': status, 'ms': ms})

        lambat = [h for h in hasil if h['ms'] > self.THRESHOLD_MS]
        avg_ms = sum(h['ms'] for h in hasil) / len(hasil)

        print(f"\n[LOAD-DB-02] POST /register × 20")
        print(f"  Rata-rata  : {avg_ms:.1f} ms")

        assert len(lambat) == 0

    def test_LOAD_DB_03_daftar_buku_berulang(self, client):
        """
        Load Test: GET /books sebanyak 50x (read-heavy scenario).
        """
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})

        hasil = []
        for _ in range(50):
            status, ms = ukur_waktu_request(client, 'GET', '/books')
            hasil.append({'status': status, 'ms': ms})

        gagal  = [h for h in hasil if h['status'] != 200]
        lambat = [h for h in hasil if h['ms'] > self.THRESHOLD_MS]
        avg_ms = sum(h['ms'] for h in hasil) / len(hasil)

        print(f"\n[LOAD-DB-03] GET /books × 50")
        print(f"  Rata-rata  : {avg_ms:.1f} ms")
        print(f"  Gagal      : {len(gagal)}")

        assert len(gagal)  == 0
        assert len(lambat) == 0


# ─────────────────────────────────────────────
# LOAD-03 : CONCURRENT / PARALLEL REQUESTS
# Simulasi pengguna bersamaan menggunakan threading
# ─────────────────────────────────────────────

class TestLoadConcurrent:

    def _request_worker(self, url, method='GET', data=None):
        """Worker thread: satu request ke URL."""
        with app.test_client() as c:
            c.post('/login', data={'username': 'admin', 'password': 'admin123'})
            mulai = time.perf_counter()
            if method == 'GET':
                r = c.get(url)
            else:
                r = c.post(url, data=data, follow_redirects=True)
            ms = round((time.perf_counter() - mulai) * 1000, 2)
            return r.status_code, ms

    def test_LOAD_CONC_01_concurrent_login_10_user(self, client):
        """
        Load Test Concurrent: 10 thread login secara bersamaan.
        Success rate harus ≥ 95%.
        """
        with app.app_context():
            init_db()

        jumlah = 10
        hasil  = []
        threads = []

        def do_login():
            with app.test_client() as c:
                mulai = time.perf_counter()
                r = c.post('/login', data={'username': 'admin', 'password': 'admin123'},
                           follow_redirects=True)
                ms = round((time.perf_counter() - mulai) * 1000, 2)
                hasil.append({'status': r.status_code, 'ms': ms})

        for _ in range(jumlah):
            t = threading.Thread(target=do_login)
            threads.append(t)

        for t in threads:
            t.start()
        for t in threads:
            t.join()

        sukses = [h for h in hasil if h['status'] == 200]
        rata   = sum(h['ms'] for h in hasil) / len(hasil) if hasil else 0
        rate   = len(sukses) / jumlah * 100

        print(f"\n[LOAD-CONC-01] Concurrent Login × {jumlah}")
        print(f"  Success rate : {rate:.0f}%")
        print(f"  Rata-rata    : {rata:.1f} ms")

        assert rate >= 95, f"Success rate {rate:.0f}% < 95%"

    def test_LOAD_CONC_02_concurrent_akses_halaman_buku(self, client):
        """
        Load Test Concurrent: 15 thread akses /books bersamaan.
        Semua harus berhasil (status 200 atau redirect yang valid).
        """
        with app.app_context():
            init_db()

        jumlah = 15
        hasil  = []

        def do_get_books():
            with app.test_client() as c:
                c.post('/login', data={'username': 'admin', 'password': 'admin123'})
                mulai = time.perf_counter()
                r = c.get('/books')
                ms = round((time.perf_counter() - mulai) * 1000, 2)
                hasil.append({'status': r.status_code, 'ms': ms})

        threads = [threading.Thread(target=do_get_books) for _ in range(jumlah)]
        for t in threads: t.start()
        for t in threads: t.join()

        sukses = [h for h in hasil if h['status'] == 200]
        rata   = sum(h['ms'] for h in hasil) / len(hasil) if hasil else 0
        rate   = len(sukses) / jumlah * 100

        print(f"\n[LOAD-CONC-02] Concurrent GET /books × {jumlah}")
        print(f"  Success rate : {rate:.0f}%")
        print(f"  Rata-rata    : {rata:.1f} ms")

        assert rate >= 95


# ─────────────────────────────────────────────
# STRESS-01 : STRESS TESTING - BEBAN TINGGI
# Menguji batas sistem dengan jumlah request berlebih
# ─────────────────────────────────────────────

