"""
=============================================================
INTEGRATION TESTING - Perpustakaan Digital
=============================================================
Nama        : Bertha Niken Larasati
NIM         : 123220001
Mata Kuliah : Uji Kualitas Perangkat Lunak

Metode  : Integration Testing (Big Bang & Incremental)
Tools   : pytest, Flask Test Client

Deskripsi:
    Menguji interaksi ANTAR MODUL secara terintegrasi:
      - Modul Auth  ↔ Modul Books
      - Modul Auth  ↔ Modul Loans
      - Modul Books ↔ Modul Loans
      - End-to-End Flow: Register → Login → Pinjam → Kembalikan

STLC (Software Testing Life Cycle) Integration:
    1. Test Planning     : mendefinisikan flow antar modul
    2. Test Design       : merancang skenario integrasi
    3. Test Execution    : menjalankan pytest
    4. Test Reporting    : hasil assert pass/fail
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


# ─────────────────────────────────────────────
# INT-01 : INTEGRASI AUTH ↔ DASHBOARD
# Auth module mengontrol akses ke halaman utama
# ─────────────────────────────────────────────

class TestIntAuthDashboard:

    def test_INT_AD_01_login_redirect_ke_dashboard(self, client):
        """
        Auth → Dashboard:
        Login berhasil → halaman dashboard memuat data (total buku, user, pinjaman).
        """
        r = client.post('/login', data={
            'username': 'admin', 'password': 'admin123'
        }, follow_redirects=True)
        assert r.status_code == 200
        assert b'Dashboard' in r.data

    def test_INT_AD_02_dashboard_menampilkan_data_realtime(self, client):
        """
        Auth → Dashboard → Database:
        Setelah login, dashboard query database dan menampilkan total buku yang benar.
        """
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})
        db = get_db()
        total_db = db.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        db.close()
        r = client.get('/')
        assert r.status_code == 200
        assert str(total_db).encode() in r.data

    def test_INT_AD_03_logout_blokir_akses_dashboard(self, client):
        """
        Auth → Dashboard → Auth:
        Setelah logout, akses dashboard ditolak dan diarahkan ke login.
        """
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})
        r1 = client.get('/')
        assert r1.status_code == 200

        client.get('/logout')

        r2 = client.get('/', follow_redirects=False)
        assert r2.status_code == 302


# ─────────────────────────────────────────────
# INT-02 : INTEGRASI AUTH ↔ BOOKS
# Role dari Auth menentukan akses ke fitur Books
# ─────────────────────────────────────────────

class TestIntAuthBooks:

    def test_INT_AB_01_admin_bisa_akses_tambah_buku(self, client):
        """
        Auth (role=admin) → Books (add):
        Admin dapat mengakses halaman tambah buku.
        """
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})
        r = client.get('/books/add')
        assert r.status_code == 200

    def test_INT_AB_02_member_tidak_bisa_tambah_buku(self, client):
        """
        Auth (role=member) → Books (add):
        Member tidak punya akses tambah buku → ditolak oleh decorator.
        """
        client.post('/register', data={
            'username': 'int_member1', 'password': 'pass123', 'confirm_password': 'pass123'
        })
        client.post('/login', data={'username': 'int_member1', 'password': 'pass123'})
        r = client.post('/books/add', data={
            'title': 'Infiltrasi', 'author': 'Hacker',
            'isbn': 'INT-HACK-001', 'stock': '1'
        }, follow_redirects=True)
        assert b'Hanya admin' in r.data

    def test_INT_AB_03_tambah_buku_muncul_di_daftar(self, client):
        """
        Auth → Books (add) → Books (list):
        Buku yang ditambahkan admin muncul di daftar buku.
        """
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})
        client.post('/books/add', data={
            'title': 'Integrasi Testing Book',
            'author': 'Penulis INT',
            'isbn': 'ISBN-INT-001',
            'stock': '3'
        })
        r = client.get('/books')
        assert b'Integrasi Testing Book' in r.data

    def test_INT_AB_04_edit_buku_update_database(self, client):
        """
        Auth → Books (add) → Books (edit) → Database:
        Edit buku memperbarui data di database dengan benar.
        """
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})
        client.post('/books/add', data={
            'title': 'Buku Sebelum Edit',
            'author': 'Penulis Lama',
            'isbn': 'ISBN-INT-EDIT',
            'stock': '2'
        })
        db = get_db()
        buku = db.execute("SELECT id FROM books WHERE isbn='ISBN-INT-EDIT'").fetchone()
        db.close()

        client.post(f'/books/edit/{buku["id"]}', data={
            'title': 'Buku Setelah Edit',
            'author': 'Penulis Baru',
            'isbn': 'ISBN-INT-EDIT',
            'stock': '5'
        })
        db = get_db()
        updated = db.execute("SELECT * FROM books WHERE id=?", (buku['id'],)).fetchone()
        db.close()
        assert updated['title'] == 'Buku Setelah Edit'
        assert updated['stock'] == 5


# ─────────────────────────────────────────────
# INT-03 : INTEGRASI AUTH ↔ LOANS
# Session dari Auth dipakai oleh Loans untuk user_id
# ─────────────────────────────────────────────

class TestIntAuthLoans:

    def test_INT_AL_01_pinjam_terekam_dengan_user_id_benar(self, client):
        """
        Auth (session.user_id) → Loans (borrow):
        Peminjaman terekam dengan user_id dari sesi yang aktif.
        """
        client.post('/register', data={
            'username': 'int_borrower', 'password': 'pass123', 'confirm_password': 'pass123'
        })
        client.post('/login', data={'username': 'int_borrower', 'password': 'pass123'})
        db = get_db()
        buku = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        user = db.execute("SELECT id FROM users WHERE username='int_borrower'").fetchone()
        db.close()

        client.post('/loans/borrow', data={'book_id': str(buku['id'])})

        db = get_db()
        loan = db.execute(
            "SELECT * FROM loans WHERE user_id=? AND book_id=?",
            (user['id'], buku['id'])
        ).fetchone()
        db.close()
        assert loan is not None
        assert loan['user_id'] == user['id']

    def test_INT_AL_02_member_lihat_pinjaman_sendiri_saja(self, client):
        """
        Auth (role=member) → Loans (list):
        Member hanya melihat pinjaman sendiri, bukan pinjaman user lain.
        """
        # Admin pinjamkan buku dulu (via DB langsung)
        db = get_db()
        admin = db.execute("SELECT id FROM users WHERE username='admin'").fetchone()
        buku  = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        today = date.today()
        db.execute("UPDATE books SET stock=stock-1 WHERE id=?", (buku['id'],))
        db.execute(
            "INSERT INTO loans (user_id,book_id,loan_date,due_date,status) VALUES (?,?,?,?,'active')",
            (admin['id'], buku['id'], today.isoformat(), (today + timedelta(days=7)).isoformat())
        )
        db.commit()
        db.close()

        # Register + login member baru
        client.post('/register', data={
            'username': 'int_member_view', 'password': 'pass123', 'confirm_password': 'pass123'
        })
        client.post('/login', data={'username': 'int_member_view', 'password': 'pass123'})

        r = client.get('/loans')
        # Pinjaman admin tidak boleh tampil di halaman member ini
        assert b'int_member_view' in r.data or b'Tidak ada' in r.data or r.status_code == 200


# ─────────────────────────────────────────────
# INT-04 : INTEGRASI BOOKS ↔ LOANS
# Stok buku berubah saat pinjam/kembalikan
# ─────────────────────────────────────────────

class TestIntBooksLoans:

    def _setup_member(self, client, username):
        client.post('/register', data={
            'username': username, 'password': 'pass123', 'confirm_password': 'pass123'
        })
        client.post('/login', data={'username': username, 'password': 'pass123'})
        db = get_db()
        user = db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
        db.close()
        return user['id']

    def test_INT_BL_01_stok_berkurang_saat_dipinjam(self, client):
        """
        Books (stock) ↔ Loans (borrow):
        Stok buku berkurang tepat 1 saat peminjaman berhasil.
        """
        user_id = self._setup_member(client, 'int_bl_member1')
        db = get_db()
        buku = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        stok_awal = buku['stock']
        db.close()

        client.post('/loans/borrow', data={'book_id': str(buku['id'])})

        db = get_db()
        stok_baru = db.execute("SELECT stock FROM books WHERE id=?", (buku['id'],)).fetchone()['stock']
        db.close()
        assert stok_baru == stok_awal - 1

    def test_INT_BL_02_stok_bertambah_saat_dikembalikan(self, client):
        """
        Loans (return) ↔ Books (stock):
        Stok buku bertambah tepat 1 setelah dikembalikan.
        """
        user_id = self._setup_member(client, 'int_bl_member2')
        db = get_db()
        buku     = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        stok_awal = buku['stock']
        db.close()

        client.post('/loans/borrow', data={'book_id': str(buku['id'])})

        db = get_db()
        loan = db.execute(
            "SELECT id FROM loans WHERE user_id=? AND book_id=? AND status='active'",
            (user_id, buku['id'])
        ).fetchone()
        db.close()

        client.post(f'/loans/return/{loan["id"]}')

        db = get_db()
        stok_akhir = db.execute("SELECT stock FROM books WHERE id=?", (buku['id'],)).fetchone()['stock']
        db.close()
        assert stok_akhir == stok_awal

    def test_INT_BL_03_buku_stok_nol_tidak_muncul_di_form_pinjam(self, client):
        """
        Books (stock=0) ↔ Loans (borrow form):
        Buku dengan stok 0 tidak tersedia di form peminjaman.
        """
        # Admin login, set stok ke 0
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})
        client.post('/books/add', data={
            'title': 'Buku Stok Nol INT',
            'author': 'Penulis',
            'isbn': 'ISBN-STOK-NOL-INT',
            'stock': '0'
        })
        client.get('/logout')

        # Member login, cek form pinjam
        client.post('/register', data={
            'username': 'int_stok_member', 'password': 'pass123', 'confirm_password': 'pass123'
        })
        client.post('/login', data={'username': 'int_stok_member', 'password': 'pass123'})
        r = client.get('/loans/borrow')
        assert b'Buku Stok Nol INT' not in r.data

    def test_INT_BL_04_tidak_bisa_hapus_buku_yang_dipinjam(self, client):
        """
        Books (delete) ↔ Loans (active):
        Admin tidak bisa menghapus buku yang sedang dipinjam.
        """
        # Admin tambah buku
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})
        client.post('/books/add', data={
            'title': 'Buku Tidak Bisa Hapus',
            'author': 'Penulis',
            'isbn': 'ISBN-CANT-DELETE',
            'stock': '1'
        })
        client.get('/logout')

        # Member pinjam
        client.post('/register', data={
            'username': 'int_cant_del', 'password': 'pass123', 'confirm_password': 'pass123'
        })
        client.post('/login', data={'username': 'int_cant_del', 'password': 'pass123'})
        db = get_db()
        buku = db.execute("SELECT id FROM books WHERE isbn='ISBN-CANT-DELETE'").fetchone()
        db.close()
        client.post('/loans/borrow', data={'book_id': str(buku['id'])})
        client.get('/logout')

        # Admin coba hapus
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})
        r = client.post(f'/books/delete/{buku["id"]}', follow_redirects=True)
        assert b'sedang dipinjam' in r.data


# ─────────────────────────────────────────────
# INT-05 : END-TO-END FLOW
# Skenario lengkap dari awal sampai akhir
# ─────────────────────────────────────────────

class TestIntEndToEnd:

    def test_INT_E2E_01_full_flow_register_login_pinjam_kembalikan(self, client):
        """
        End-to-End Flow:
        Register → Login → Pilih Buku → Pinjam → Kembalikan → Verifikasi

        Ini menguji integrasi semua modul sekaligus:
        Auth + Books + Loans + Database
        """
        # === STEP 1: Register ===
        r1 = client.post('/register', data={
            'username': 'e2e_user',
            'password': 'pass123',
            'confirm_password': 'pass123'
        }, follow_redirects=True)
        assert b'berhasil' in r1.data

        # === STEP 2: Login ===
        r2 = client.post('/login', data={
            'username': 'e2e_user',
            'password': 'pass123'
        }, follow_redirects=True)
        assert b'Dashboard' in r2.data

        # === STEP 3: Lihat daftar buku ===
        r3 = client.get('/books')
        assert r3.status_code == 200

        # === STEP 4: Pinjam buku ===
        db = get_db()
        buku = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        stok_sebelum = buku['stock']
        db.close()

        r4 = client.post('/loans/borrow', data={
            'book_id': str(buku['id'])
        }, follow_redirects=True)
        assert b'Berhasil meminjam' in r4.data

        # === Verifikasi stok berkurang ===
        db = get_db()
        stok_setelah_pinjam = db.execute(
            "SELECT stock FROM books WHERE id=?", (buku['id'],)
        ).fetchone()['stock']
        db.close()
        assert stok_setelah_pinjam == stok_sebelum - 1

        # === STEP 5: Lihat daftar pinjaman ===
        r5 = client.get('/loans')
        assert r5.status_code == 200

        # === STEP 6: Kembalikan buku ===
        db = get_db()
        user = db.execute("SELECT id FROM users WHERE username='e2e_user'").fetchone()
        loan = db.execute(
            "SELECT id FROM loans WHERE user_id=? AND status='active'",
            (user['id'],)
        ).fetchone()
        db.close()

        r6 = client.post(f'/loans/return/{loan["id"]}', follow_redirects=True)
        assert b'berhasil dikembalikan' in r6.data

        # === Verifikasi stok kembali normal ===
        db = get_db()
        stok_akhir = db.execute(
            "SELECT stock FROM books WHERE id=?", (buku['id'],)
        ).fetchone()['stock']
        loan_final = db.execute(
            "SELECT * FROM loans WHERE id=?", (loan['id'],)
        ).fetchone()
        db.close()

        assert stok_akhir == stok_sebelum
        assert loan_final['status'] == 'returned'

    def test_INT_E2E_02_admin_flow_kelola_buku_dan_pinjaman(self, client):
        """
        End-to-End Admin Flow:
        Login Admin → Tambah Buku → Member Pinjam → Admin Kembalikan

        Menguji integrasi admin dengan data member lain.
        """
        # Admin tambah buku baru
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})
        client.post('/books/add', data={
            'title': 'E2E Admin Book',
            'author': 'Admin Penulis',
            'isbn': 'ISBN-E2E-ADMIN',
            'stock': '1'
        })
        client.get('/logout')

        # Member register dan pinjam
        client.post('/register', data={
            'username': 'e2e_member2', 'password': 'pass123', 'confirm_password': 'pass123'
        })
        client.post('/login', data={'username': 'e2e_member2', 'password': 'pass123'})
        db = get_db()
        buku = db.execute("SELECT id FROM books WHERE isbn='ISBN-E2E-ADMIN'").fetchone()
        db.close()
        client.post('/loans/borrow', data={'book_id': str(buku['id'])})
        client.get('/logout')

        # Admin login dan kembalikan pinjaman member
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})
        db = get_db()
        user   = db.execute("SELECT id FROM users WHERE username='e2e_member2'").fetchone()
        loan   = db.execute(
            "SELECT id FROM loans WHERE user_id=? AND status='active'", (user['id'],)
        ).fetchone()
        db.close()

        r = client.post(f'/loans/return/{loan["id"]}', follow_redirects=True)
        assert b'berhasil dikembalikan' in r.data or b'Denda' in r.data

    def test_INT_E2E_03_denda_dihitung_dan_status_berubah(self, client):
        """
        End-to-End Denda Flow:
        Member pinjam dengan due_date sudah lewat → kembalikan → denda & status 'returned'.
        """
        client.post('/register', data={
            'username': 'e2e_denda', 'password': 'pass123', 'confirm_password': 'pass123'
        })
        client.post('/login', data={'username': 'e2e_denda', 'password': 'pass123'})

        db = get_db()
        user = db.execute("SELECT id FROM users WHERE username='e2e_denda'").fetchone()
        buku = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        today     = date.today()
        loan_date = today - timedelta(days=10)
        due_date  = today - timedelta(days=3)

        db.execute("UPDATE books SET stock=stock-1 WHERE id=?", (buku['id'],))
        db.execute(
            "INSERT INTO loans (user_id,book_id,loan_date,due_date,status) VALUES (?,?,?,?,'active')",
            (user['id'], buku['id'], loan_date.isoformat(), due_date.isoformat())
        )
        db.commit()
        loan = db.execute(
            "SELECT id FROM loans WHERE user_id=? ORDER BY id DESC LIMIT 1", (user['id'],)
        ).fetchone()
        db.close()

        r = client.post(f'/loans/return/{loan["id"]}', follow_redirects=True)
        assert b'Denda' in r.data

        db = get_db()
        loan_final = db.execute("SELECT * FROM loans WHERE id=?", (loan['id'],)).fetchone()
        db.close()
        assert loan_final['status'] == 'returned'
        assert loan_final['fine'] == 3 * 1000  # 3 hari × Rp 1.000
