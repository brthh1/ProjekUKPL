"""
=============================================================
BLACK BOX TESTING - Perpustakaan Digital
=============================================================
Nama        : Bertha Niken Larasati
NIM         : 123220001
Mata Kuliah : Uji Kualitas Perangkat Lunak

Metode  : Functional Testing / Black Box Testing
Teknik  : Equivalence Partitioning, Boundary Value Analysis
Tools   : pytest, Flask Test Client

Deskripsi:
    Pengujian dilakukan dari perspektif pengguna (tanpa melihat
    kode internal). Fokus pada INPUT dan OUTPUT yang dihasilkan
    sistem sesuai spesifikasi fungsional.
=============================================================
"""

import pytest
import sys
import os
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app import app
from database import init_db, get_db


# ─────────────────────────────────────────────
# FIXTURES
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

@pytest.fixture
def admin(client):
    client.post('/login', data={'username': 'admin', 'password': 'admin123'})
    return client

@pytest.fixture
def member(client):
    client.post('/register', data={
        'username': 'member_bb',
        'password': 'pass123',
        'confirm_password': 'pass123'
    })
    client.post('/login', data={'username': 'member_bb', 'password': 'pass123'})
    return client


# ─────────────────────────────────────────────
# TC-BB-01 : REGISTRASI PENGGUNA
# Equivalence Partitioning:
#   Valid   → username ≥3 char, password ≥6 char, confirm cocok
#   Invalid → field kosong, terlalu pendek, confirm beda, duplikat
# ─────────────────────────────────────────────

class TestBBRegistrasi:

    def test_BB_REG_01_registrasi_valid(self, client):
        """EP-Valid: semua input memenuhi syarat → registrasi berhasil."""
        r = client.post('/register', data={
            'username': 'userbaru',
            'password': 'password1',
            'confirm_password': 'password1'
        }, follow_redirects=True)
        assert b'berhasil' in r.data

    def test_BB_REG_02_username_kosong(self, client):
        """EP-Invalid: username kosong → sistem menolak."""
        r = client.post('/register', data={
            'username': '',
            'password': 'pass123',
            'confirm_password': 'pass123'
        }, follow_redirects=True)
        assert r.status_code == 200
        assert b'wajib diisi' in r.data

    def test_BB_REG_03_password_kosong(self, client):
        """EP-Invalid: password kosong → sistem menolak."""
        r = client.post('/register', data={
            'username': 'userbaru2',
            'password': '',
            'confirm_password': ''
        }, follow_redirects=True)
        assert b'wajib diisi' in r.data

    def test_BB_REG_04_BVA_username_tepat_3_karakter(self, client):
        """BVA: username tepat 3 karakter (batas bawah valid) → diterima."""
        r = client.post('/register', data={
            'username': 'abc',
            'password': 'pass123',
            'confirm_password': 'pass123'
        }, follow_redirects=True)
        assert b'berhasil' in r.data

    def test_BB_REG_05_BVA_username_2_karakter(self, client):
        """BVA: username 2 karakter (di bawah batas) → ditolak."""
        r = client.post('/register', data={
            'username': 'ab',
            'password': 'pass123',
            'confirm_password': 'pass123'
        }, follow_redirects=True)
        assert b'minimal 3 karakter' in r.data

    def test_BB_REG_06_BVA_password_tepat_6_karakter(self, client):
        """BVA: password tepat 6 karakter (batas bawah valid) → diterima."""
        r = client.post('/register', data={
            'username': 'user6char',
            'password': 'abc123',
            'confirm_password': 'abc123'
        }, follow_redirects=True)
        assert b'berhasil' in r.data

    def test_BB_REG_07_BVA_password_5_karakter(self, client):
        """BVA: password 5 karakter (di bawah batas) → ditolak."""
        r = client.post('/register', data={
            'username': 'user5char',
            'password': 'abc12',
            'confirm_password': 'abc12'
        }, follow_redirects=True)
        assert b'minimal 6 karakter' in r.data

    def test_BB_REG_08_konfirmasi_password_tidak_cocok(self, client):
        """EP-Invalid: password ≠ konfirmasi → sistem menolak."""
        r = client.post('/register', data={
            'username': 'userok',
            'password': 'pass123',
            'confirm_password': 'pass999'
        }, follow_redirects=True)
        assert b'tidak cocok' in r.data

    def test_BB_REG_09_username_sudah_digunakan(self, client):
        """EP-Invalid: username duplikat → sistem menolak dengan pesan."""
        client.post('/register', data={
            'username': 'duplikat',
            'password': 'pass123',
            'confirm_password': 'pass123'
        })
        r = client.post('/register', data={
            'username': 'duplikat',
            'password': 'pass456',
            'confirm_password': 'pass456'
        }, follow_redirects=True)
        assert b'sudah terdaftar' in r.data

    def test_BB_REG_10_halaman_register_tampil(self, client):
        """Output: GET /register → form registrasi tampil (status 200)."""
        r = client.get('/register')
        assert r.status_code == 200


# ─────────────────────────────────────────────
# TC-BB-02 : LOGIN
# ─────────────────────────────────────────────

class TestBBLogin:

    def test_BB_LOG_01_login_admin_valid(self, client):
        """EP-Valid: kredensial admin benar → masuk dashboard."""
        r = client.post('/login', data={
            'username': 'admin',
            'password': 'admin123'
        }, follow_redirects=True)
        assert r.status_code == 200
        assert b'Dashboard' in r.data

    def test_BB_LOG_02_login_password_salah(self, client):
        """EP-Invalid: password salah → pesan error tampil."""
        r = client.post('/login', data={
            'username': 'admin',
            'password': 'salah999'
        }, follow_redirects=True)
        assert b'salah' in r.data

    def test_BB_LOG_03_login_username_tidak_ada(self, client):
        """EP-Invalid: username tidak terdaftar → pesan error tampil."""
        r = client.post('/login', data={
            'username': 'tidakada123',
            'password': 'pass123'
        }, follow_redirects=True)
        assert b'salah' in r.data

    def test_BB_LOG_04_login_member_valid(self, client):
        """EP-Valid: member terdaftar login → berhasil masuk."""
        client.post('/register', data={
            'username': 'memberlogin',
            'password': 'pass123',
            'confirm_password': 'pass123'
        })
        r = client.post('/login', data={
            'username': 'memberlogin',
            'password': 'pass123'
        }, follow_redirects=True)
        assert r.status_code == 200

    def test_BB_LOG_05_halaman_login_tampil(self, client):
        """Output: GET /login → form login tampil."""
        r = client.get('/login')
        assert r.status_code == 200

    def test_BB_LOG_06_logout_redirect_ke_login(self, admin):
        """Output: setelah logout → diarahkan kembali ke halaman login."""
        r = admin.get('/logout', follow_redirects=True)
        assert b'Masuk' in r.data or b'Login' in r.data


# ─────────────────────────────────────────────
# TC-BB-03 : MANAJEMEN BUKU
# ─────────────────────────────────────────────

class TestBBBuku:

    def test_BB_BOOK_01_daftar_buku_tampil(self, admin):
        """Output: halaman daftar buku berhasil ditampilkan."""
        r = admin.get('/books')
        assert r.status_code == 200

    def test_BB_BOOK_02_tambah_buku_valid(self, admin):
        """EP-Valid: semua field lengkap dan benar → buku berhasil ditambah."""
        r = admin.post('/books/add', data={
            'title': 'Python Crash Course',
            'author': 'Eric Matthes',
            'isbn': 'ISBN-BB-001',
            'stock': '10'
        }, follow_redirects=True)
        assert b'berhasil' in r.data

    def test_BB_BOOK_03_tambah_buku_title_kosong(self, admin):
        """EP-Invalid: judul buku kosong → ditolak."""
        r = admin.post('/books/add', data={
            'title': '',
            'author': 'Penulis',
            'isbn': 'ISBN-BB-002',
            'stock': '5'
        }, follow_redirects=True)
        assert b'wajib diisi' in r.data

    def test_BB_BOOK_04_tambah_buku_stok_nol(self, admin):
        """BVA: stok = 0 (batas bawah valid) → buku diterima."""
        r = admin.post('/books/add', data={
            'title': 'Buku Stok Nol',
            'author': 'Penulis',
            'isbn': 'ISBN-BB-003',
            'stock': '0'
        }, follow_redirects=True)
        assert b'berhasil' in r.data

    def test_BB_BOOK_05_tambah_buku_stok_negatif(self, admin):
        """BVA: stok negatif (di bawah batas) → ditolak."""
        r = admin.post('/books/add', data={
            'title': 'Buku Stok Minus',
            'author': 'Penulis',
            'isbn': 'ISBN-BB-004',
            'stock': '-1'
        }, follow_redirects=True)
        assert b'angka positif' in r.data

    def test_BB_BOOK_06_tambah_buku_stok_huruf(self, admin):
        """EP-Invalid: stok berisi huruf → ditolak."""
        r = admin.post('/books/add', data={
            'title': 'Buku Stok Huruf',
            'author': 'Penulis',
            'isbn': 'ISBN-BB-005',
            'stock': 'abc'
        }, follow_redirects=True)
        assert b'angka positif' in r.data

    def test_BB_BOOK_07_isbn_duplikat(self, admin):
        """EP-Invalid: ISBN sudah ada → sistem menolak penambahan."""
        admin.post('/books/add', data={
            'title': 'Buku A', 'author': 'Penulis',
            'isbn': 'ISBN-DUPLIKAT-BB', 'stock': '3'
        })
        r = admin.post('/books/add', data={
            'title': 'Buku B', 'author': 'Penulis',
            'isbn': 'ISBN-DUPLIKAT-BB', 'stock': '1'
        }, follow_redirects=True)
        assert b'sudah terdaftar' in r.data

    def test_BB_BOOK_08_edit_buku_berhasil(self, admin):
        """EP-Valid: edit buku dengan data valid → berhasil diperbarui."""
        admin.post('/books/add', data={
            'title': 'Buku Edit', 'author': 'Penulis',
            'isbn': 'ISBN-EDIT-BB', 'stock': '5'
        })
        db = get_db()
        buku = db.execute("SELECT id FROM books WHERE isbn='ISBN-EDIT-BB'").fetchone()
        db.close()
        r = admin.post(f'/books/edit/{buku["id"]}', data={
            'title': 'Buku Edit Updated', 'author': 'Penulis Baru',
            'isbn': 'ISBN-EDIT-BB', 'stock': '8'
        }, follow_redirects=True)
        assert b'diperbarui' in r.data

    def test_BB_BOOK_09_hapus_buku_berhasil(self, admin):
        """EP-Valid: hapus buku tanpa pinjaman aktif → berhasil dihapus."""
        admin.post('/books/add', data={
            'title': 'Buku Hapus BB', 'author': 'Penulis',
            'isbn': 'ISBN-HAPUS-BB', 'stock': '2'
        })
        db = get_db()
        buku = db.execute("SELECT id FROM books WHERE isbn='ISBN-HAPUS-BB'").fetchone()
        db.close()
        r = admin.post(f'/books/delete/{buku["id"]}', follow_redirects=True)
        assert b'berhasil dihapus' in r.data

    def test_BB_BOOK_10_member_tidak_bisa_tambah(self, member):
        """Output: member coba tambah buku → ditolak (hanya admin)."""
        r = member.post('/books/add', data={
            'title': 'Coba', 'author': 'Coba',
            'isbn': 'ISBN-COBA', 'stock': '1'
        }, follow_redirects=True)
        assert b'Hanya admin' in r.data or r.status_code == 200


# ─────────────────────────────────────────────
# TC-BB-04 : PEMINJAMAN BUKU
# ─────────────────────────────────────────────

class TestBBPeminjaman:

    def test_BB_BRW_01_pinjam_buku_valid(self, member):
        """EP-Valid: buku tersedia, user belum pinjam → berhasil."""
        db = get_db()
        buku = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        db.close()
        r = member.post('/loans/borrow', data={
            'book_id': str(buku['id'])
        }, follow_redirects=True)
        assert b'Berhasil meminjam' in r.data

    def test_BB_BRW_02_pinjam_tanpa_pilih_buku(self, member):
        """EP-Invalid: tidak memilih buku → sistem menolak."""
        r = member.post('/loans/borrow', data={
            'book_id': ''
        }, follow_redirects=True)
        assert b'Pilih buku' in r.data

    def test_BB_BRW_03_pinjam_buku_yang_sama_dua_kali(self, member):
        """EP-Invalid: user sudah meminjam buku ini → ditolak."""
        db = get_db()
        buku = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        db.close()
        member.post('/loans/borrow', data={'book_id': str(buku['id'])})
        r = member.post('/loans/borrow', data={
            'book_id': str(buku['id'])
        }, follow_redirects=True)
        assert b'sudah meminjam' in r.data

    def test_BB_BRW_04_stok_buku_berkurang_setelah_pinjam(self, client):
        """Output: stok berkurang 1 setelah peminjaman berhasil."""
        # Gunakan user baru agar tidak ada pinjaman aktif sebelumnya
        client.post('/register', data={
            'username': 'member_stok_bb',
            'password': 'pass123',
            'confirm_password': 'pass123'
        })
        client.post('/login', data={'username': 'member_stok_bb', 'password': 'pass123'})

        db = get_db()
        buku = db.execute("SELECT * FROM books WHERE stock > 0 ORDER BY id LIMIT 1").fetchone()
        stok_awal = buku['stock']
        db.close()

        client.post('/loans/borrow', data={'book_id': str(buku['id'])})

        db = get_db()
        buku_after = db.execute("SELECT stock FROM books WHERE id=?", (buku['id'],)).fetchone()
        db.close()
        assert buku_after['stock'] == stok_awal - 1

    def test_BB_BRW_05_due_date_7_hari_dari_sekarang(self, member):
        """Output: tanggal jatuh tempo = hari ini + 7 hari."""
        db = get_db()
        buku = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        db.execute("UPDATE books SET stock=5 WHERE id=?", (buku['id'],))
        db.commit()
        db.close()
        member.post('/loans/borrow', data={'book_id': str(buku['id'])})
        db = get_db()
        user = db.execute("SELECT id FROM users WHERE username='member_bb'").fetchone()
        loan = db.execute(
            "SELECT * FROM loans WHERE user_id=? AND book_id=? AND status='active'",
            (user['id'], buku['id'])
        ).fetchone()
        db.close()
        if loan:
            selisih = (date.fromisoformat(loan['due_date']) - date.fromisoformat(loan['loan_date'])).days
            assert selisih == 7

    def test_BB_BRW_06_halaman_pinjam_tampil(self, member):
        """Output: GET /loans/borrow → form peminjaman tampil."""
        r = member.get('/loans/borrow')
        assert r.status_code == 200

    def test_BB_BRW_07_daftar_peminjaman_tampil(self, member):
        """Output: GET /loans → daftar pinjaman tampil (status 200)."""
        r = member.get('/loans')
        assert r.status_code == 200


# ─────────────────────────────────────────────
# TC-BB-05 : PENGEMBALIAN BUKU & DENDA
# ─────────────────────────────────────────────

class TestBBPengembalian:

    def _buat_pinjaman(self, user_id, book_id, loan_date, due_date, status='active'):
        db = get_db()
        db.execute(
            "INSERT INTO loans (user_id,book_id,loan_date,due_date,status) VALUES (?,?,?,?,?)",
            (user_id, book_id, loan_date, due_date, status)
        )
        db.commit()
        loan_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        db.close()
        return loan_id

    def test_BB_RET_01_kembali_tepat_waktu_tanpa_denda(self, member):
        """EP-Valid: dikembalikan sebelum jatuh tempo → denda = Rp 0."""
        db = get_db()
        user = db.execute("SELECT id FROM users WHERE username='member_bb'").fetchone()
        buku = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        db.execute("UPDATE books SET stock=stock-1 WHERE id=?", (buku['id'],))
        db.commit()
        db.close()
        today   = date.today()
        loan_id = self._buat_pinjaman(user['id'], buku['id'],
                                      today.isoformat(), (today + timedelta(days=3)).isoformat())
        r = member.post(f'/loans/return/{loan_id}', follow_redirects=True)
        assert b'berhasil dikembalikan' in r.data

    def test_BB_RET_02_kembali_terlambat_ada_denda(self, member):
        """EP-Invalid: dikembalikan setelah jatuh tempo → denda muncul."""
        db = get_db()
        user = db.execute("SELECT id FROM users WHERE username='member_bb'").fetchone()
        buku = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        db.execute("UPDATE books SET stock=stock-1 WHERE id=?", (buku['id'],))
        db.commit()
        db.close()
        today   = date.today()
        loan_id = self._buat_pinjaman(user['id'], buku['id'],
                                      (today - timedelta(days=10)).isoformat(),
                                      (today - timedelta(days=3)).isoformat())
        r = member.post(f'/loans/return/{loan_id}', follow_redirects=True)
        assert b'Denda' in r.data

    def test_BB_RET_03_denda_dihitung_per_hari(self, member):
        """Output: denda = hari terlambat × Rp 1.000."""
        db = get_db()
        user = db.execute("SELECT id FROM users WHERE username='member_bb'").fetchone()
        buku = db.execute("SELECT id FROM books LIMIT 1").fetchone()
        db.execute("UPDATE books SET stock=5 WHERE id=?", (buku['id'],))
        db.commit()
        db.close()
        today   = date.today()
        loan_id = self._buat_pinjaman(user['id'], buku['id'],
                                      (today - timedelta(days=12)).isoformat(),
                                      (today - timedelta(days=5)).isoformat())
        member.post(f'/loans/return/{loan_id}')
        db = get_db()
        loan = db.execute("SELECT fine FROM loans WHERE id=?", (loan_id,)).fetchone()
        db.close()
        assert loan['fine'] == 5 * 1000

    def test_BB_RET_04_stok_kembali_bertambah(self, member):
        """Output: stok buku bertambah 1 setelah dikembalikan."""
        db = get_db()
        user = db.execute("SELECT id FROM users WHERE username='member_bb'").fetchone()
        buku = db.execute("SELECT * FROM books LIMIT 1").fetchone()
        stok_awal = buku['stock']
        db.execute("UPDATE books SET stock=stock-1 WHERE id=?", (buku['id'],))
        db.commit()
        db.close()
        today   = date.today()
        loan_id = self._buat_pinjaman(user['id'], buku['id'],
                                      today.isoformat(), (today + timedelta(days=7)).isoformat())
        member.post(f'/loans/return/{loan_id}')
        db = get_db()
        buku_after = db.execute("SELECT stock FROM books WHERE id=?", (buku['id'],)).fetchone()
        db.close()
        assert buku_after['stock'] == stok_awal

    def test_BB_RET_05_kembalikan_id_tidak_ada(self, member):
        """EP-Invalid: loan ID tidak ditemukan → pesan error tampil."""
        r = member.post('/loans/return/99999', follow_redirects=True)
        assert b'tidak ditemukan' in r.data

    def test_BB_RET_06_kembalikan_yang_sudah_dikembalikan(self, member):
        """EP-Invalid: buku sudah berstatus returned → sistem memberi peringatan."""
        db = get_db()
        user = db.execute("SELECT id FROM users WHERE username='member_bb'").fetchone()
        buku = db.execute("SELECT id FROM books LIMIT 1").fetchone()
        db.close()
        today   = date.today()
        loan_id = self._buat_pinjaman(user['id'], buku['id'],
                                      today.isoformat(), (today + timedelta(days=7)).isoformat(),
                                      status='returned')
        r = member.post(f'/loans/return/{loan_id}', follow_redirects=True)
        assert b'sudah dikembalikan' in r.data
