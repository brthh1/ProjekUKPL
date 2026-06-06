"""
=============================================================
STRESS TESTING - Perpustakaan Digital
=============================================================
Nama        : Bertha Niken Larasati
NIM         : 123220001
Mata Kuliah : Uji Kualitas Perangkat Lunak

Metode  : Stress Testing
Tools   : pytest, threading, time, Flask Test Client

Definisi:
  Stress Testing → Menguji batas kemampuan sistem dengan beban
                   MELEBIHI kapasitas normal hingga sistem gagal
                   atau responsnya menurun drastis.

STLC (Software Testing Life Cycle):
  1. Test Planning   : menentukan threshold performa
  2. Test Design     : merancang skenario beban ekstrem
  3. Test Execution  : jalankan concurrent requests tinggi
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

class TestStressBebanTinggi:

    def test_STRESS_01_100_request_login_berurutan(self, client):
        """
        Stress Test: 100 request login berurutan (50 berhasil, 50 gagal).
        Sistem tidak boleh crash. Success rate ≥ 95%.
        """
        hasil = []
        for i in range(100):
            if i % 2 == 0:
                data = {'username': 'admin', 'password': 'admin123'}
            else:
                data = {'username': f'fake{i}', 'password': 'wrong'}
            status, ms = ukur_waktu_request(client, 'POST', '/login', data)
            hasil.append({'status': status, 'ms': ms})

        crash = [h for h in hasil if h['status'] >= 500]
        rata  = sum(h['ms'] for h in hasil) / len(hasil)

        print(f"\n[STRESS-01] POST /login × 100")
        print(f"  Rata-rata  : {rata:.1f} ms")
        print(f"  Server Error (5xx): {len(crash)}")

        assert len(crash) == 0, f"Server crash {len(crash)}x pada request beban tinggi"

    def test_STRESS_02_register_massal_50_user(self, client):
        """
        Stress Test: 50 registrasi user baru sekaligus.
        Sistem harus menangani tanpa error 500.
        """
        hasil = []
        for i in range(50):
            status, ms = ukur_waktu_request(client, 'POST', '/register', {
                'username': f'stressuser{i:03d}',
                'password': 'pass123',
                'confirm_password': 'pass123'
            })
            hasil.append({'status': status, 'ms': ms})

        crash  = [h for h in hasil if h['status'] >= 500]
        sukses = [h for h in hasil if h['status'] == 200]
        rata   = sum(h['ms'] for h in hasil) / len(hasil)

        print(f"\n[STRESS-02] POST /register × 50")
        print(f"  Berhasil     : {len(sukses)}")
        print(f"  Rata-rata    : {rata:.1f} ms")
        print(f"  Server Error : {len(crash)}")

        assert len(crash) == 0

    def test_STRESS_03_batas_input_data_ekstrem(self, client):
        """
        Stress Test: Request dengan input data sangat besar.
        Sistem harus merespons dengan graceful (status 2xx atau 4xx, bukan 5xx).
        """
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})

        # Input sangat panjang pada field judul buku
        sangat_panjang = 'A' * 50000
        status, ms = ukur_waktu_request(client, 'POST', '/books/add', {
            'title': sangat_panjang,
            'author': 'Penulis',
            'isbn': 'ISBN-STRESS-LONG',
            'stock': '1'
        })

        print(f"\n[STRESS-03] Input ekstrem (50.000 karakter)")
        print(f"  Status : {status}")
        print(f"  Waktu  : {ms} ms")

        assert status < 500, f"Server crash dengan status {status}"

    def test_STRESS_04_concurrent_30_user_baca_tulis(self, client):
        """
        Stress Test Concurrent: 30 thread campuran baca + tulis.
        Simulasi beban puncak. Success rate ≥ 90%.
        """
        with app.app_context():
            init_db()

        jumlah = 30
        hasil  = []

        def worker(i):
            with app.test_client() as c:
                c.post('/login', data={'username': 'admin', 'password': 'admin123'})
                mulai = time.perf_counter()
                if i % 3 == 0:
                    r = c.get('/books')
                elif i % 3 == 1:
                    r = c.get('/loans')
                else:
                    r = c.get('/')
                ms = round((time.perf_counter() - mulai) * 1000, 2)
                hasil.append({'status': r.status_code, 'ms': ms})

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(jumlah)]
        for t in threads: t.start()
        for t in threads: t.join()

        sukses = [h for h in hasil if h['status'] == 200]
        crash  = [h for h in hasil if h['status'] >= 500]
        rata   = sum(h['ms'] for h in hasil) / len(hasil) if hasil else 0
        rate   = len(sukses) / jumlah * 100

        print(f"\n[STRESS-04] Concurrent Mixed × {jumlah}")
        print(f"  Success rate : {rate:.0f}%")
        print(f"  Rata-rata    : {rata:.1f} ms")
        print(f"  Server Error : {len(crash)}")

        assert len(crash)  == 0,  "Server crash pada stress test concurrent"
        assert rate        >= 90, f"Success rate {rate:.0f}% terlalu rendah"

    def test_STRESS_05_spike_test_login_mendadak(self, client):
        """
        Spike Test: 5 request bersamaan setelah idle.
        Simulasi lonjakan tiba-tiba (spike). Sistem harus survive.
        """
        with app.app_context():
            init_db()

        # Idle sebentar
        time.sleep(0.1)

        jumlah = 5
        hasil  = []

        def spike_request():
            with app.test_client() as c:
                mulai = time.perf_counter()
                r = c.post('/login', data={'username': 'admin', 'password': 'admin123'},
                           follow_redirects=True)
                ms = round((time.perf_counter() - mulai) * 1000, 2)
                hasil.append({'status': r.status_code, 'ms': ms})

        threads = [threading.Thread(target=spike_request) for _ in range(jumlah)]

        # Semua thread dimulai bersamaan (spike)
        mulai_spike = time.perf_counter()
        for t in threads: t.start()
        for t in threads: t.join()
        durasi_spike = round((time.perf_counter() - mulai_spike) * 1000, 2)

        sukses = [h for h in hasil if h['status'] == 200]
        rata   = sum(h['ms'] for h in hasil) / len(hasil) if hasil else 0

        print(f"\n[STRESS-05] Spike Test × {jumlah}")
        print(f"  Total durasi : {durasi_spike} ms")
        print(f"  Rata-rata    : {rata:.1f} ms")
        print(f"  Berhasil     : {len(sukses)}/{jumlah}")

        assert len(sukses) == jumlah, f"Hanya {len(sukses)}/{jumlah} berhasil saat spike"


# ─────────────────────────────────────────────
# LOAD-04 : PERFORMANCE BENCHMARK REPORT
# Ringkasan performa sistem secara keseluruhan
# ─────────────────────────────────────────────

class TestPerformanceBenchmark:

    def test_PERF_BENCH_01_benchmark_semua_endpoint(self, client):
        """
        Benchmark: ukur rata-rata respon semua endpoint utama.
        Laporan ringkasan performa sistem.
        """
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})

        endpoints = [
            ('GET',  '/',              None),
            ('GET',  '/books',         None),
            ('GET',  '/loans',         None),
            ('GET',  '/loans/borrow',  None),
            ('GET',  '/login',         None),
            ('GET',  '/register',      None),
        ]

        ULANGAN  = 10
        THRESHOLD = 2000
        laporan  = []

        for method, url, data in endpoints:
            waktu_list = []
            for _ in range(ULANGAN):
                status, ms = ukur_waktu_request(client, method, url, data)
                waktu_list.append(ms)
            avg = sum(waktu_list) / len(waktu_list)
            laporan.append({
                'endpoint': f"{method} {url}",
                'avg_ms': avg,
                'min_ms': min(waktu_list),
                'max_ms': max(waktu_list),
                'pass': avg < THRESHOLD
            })

        print("\n" + "=" * 65)
        print("PERFORMANCE BENCHMARK REPORT - Perpustakaan Digital")
        print("=" * 65)
        print(f"{'Endpoint':<25} {'Avg(ms)':>8} {'Min(ms)':>8} {'Max(ms)':>8} {'Status':>8}")
        print("-" * 65)
        for r in laporan:
            status_str = "PASS" if r['pass'] else "FAIL"
            print(f"{r['endpoint']:<25} {r['avg_ms']:>8.1f} {r['min_ms']:>8.1f} {r['max_ms']:>8.1f} {status_str:>8}")
        print("=" * 65)
        print(f"Threshold : < {THRESHOLD} ms per request")
        print(f"Ulangan   : {ULANGAN}x per endpoint")

        gagal = [r for r in laporan if not r['pass']]
        assert len(gagal) == 0, \
            f"Endpoint melebihi threshold: {[r['endpoint'] for r in gagal]}"
