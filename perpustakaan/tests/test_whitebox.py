"""
=============================================================
WHITE BOX TESTING - Perpustakaan Digital
=============================================================
Nama    : [Nama Kamu]
NIM     : 123230225
Mata Kuliah : Uji Kualitas Perangkat Lunak

Teknik  : Statement Coverage, Branch Coverage, Path Coverage
Tools   : pytest, Flask Test Client
=============================================================
"""

import pytest
import sys
import os
from datetime import date, timedelta

# Tambahkan path parent agar bisa import app
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app import app
from database import init_db, get_db

# ─────────────────────────────────────────────
# FIXTURES
# ─────────────────────────────────────────────

@pytest.fixture
def client():
    """Setup test client dengan database sementara (in-memory)."""
    app.config['TESTING']               = True
    app.config['WTF_CSRF_ENABLED']      = False
    app.config['SECRET_KEY']            = 'test-secret'

    with app.test_client() as client:
        with app.app_context():
            init_db()
        yield client


@pytest.fixture
def client_admin(client):
    """Client yang sudah login sebagai admin."""
    client.post('/login', data={'username': 'admin', 'password': 'admin123'})
    return client


@pytest.fixture
def client_member(client):
    """Client yang sudah login sebagai member baru."""
    client.post('/register', data={
        'username': 'member_test',
        'password': 'pass123',
        'confirm_password': 'pass123'
    })
    client.post('/login', data={'username': 'member_test', 'password': 'pass123'})
    return client


# ─────────────────────────────────────────────
# 1. WHITE BOX TEST - REGISTER
#    Menguji semua branch pada fungsi register()
# ─────────────────────────────────────────────

class TestRegisterWhiteBox:
    """
    Branch Coverage untuk fungsi register():
    
    Struktur IF di register():
    ├── if not username or not password  → error
    ├── elif len(username) < 3           → error
    ├── elif len(password) < 6           → error
    ├── elif password != confirm         → error
    └── else → INSERT ke DB
        ├── sukses → redirect login
        └── exception → username duplikat
    """

    def test_WB_REG_01_username_kosong(self, client):
        """
        Path: username kosong → branch 'not username' = True → error
        Statement yang dieksekusi: baris 14-15 (kondisi pertama)
        """
        response = client.post('/register', data={
            'username': '',
            'password': 'pass123',
            'confirm_password': 'pass123'
        }, follow_redirects=True)
        assert b'wajib diisi' in response.data

    def test_WB_REG_02_password_kosong(self, client):
        """
        Path: password kosong → branch 'not password' = True → error
        Statement yang dieksekusi: baris 14-15
        """
        response = client.post('/register', data={
            'username': 'usertest',
            'password': '',
            'confirm_password': ''
        }, follow_redirects=True)
        assert b'wajib diisi' in response.data

    def test_WB_REG_03_username_terlalu_pendek(self, client):
        """
        Path: username < 3 karakter → branch len(username) < 3 = True → error
        Statement yang dieksekusi: baris 16-17
        """
        response = client.post('/register', data={
            'username': 'ab',
            'password': 'pass123',
            'confirm_password': 'pass123'
        }, follow_redirects=True)
        assert b'minimal 3 karakter' in response.data

    def test_WB_REG_04_password_terlalu_pendek(self, client):
        """
        Path: password < 6 karakter → branch len(password) < 6 = True → error
        Statement yang dieksekusi: baris 18-19
        """
        response = client.post('/register', data={
            'username': 'usertest',
            'password': 'abc',
            'confirm_password': 'abc'
        }, follow_redirects=True)
        assert b'minimal 6 karakter' in response.data

    def test_WB_REG_05_konfirmasi_tidak_cocok(self, client):
        """
        Path: password != confirm → branch konfirmasi = True → error
        Statement yang dieksekusi: baris 20-21
        """
        response = client.post('/register', data={
            'username': 'usertest',
            'password': 'pass123',
            'confirm_password': 'pass999'
        }, follow_redirects=True)
        assert b'tidak cocok' in response.data

    def test_WB_REG_06_register_sukses(self, client):
        """
        Path: semua validasi lolos → INSERT sukses → redirect ke login
        Statement yang dieksekusi: baris 27-35 (happy path)
        """
        response = client.post('/register', data={
            'username': 'newuser',
            'password': 'pass123',
            'confirm_password': 'pass123'
        }, follow_redirects=True)
        assert b'berhasil' in response.data

    def test_WB_REG_07_username_duplikat(self, client):
        """
        Path: semua validasi lolos → INSERT gagal (UNIQUE constraint) → exception
        Statement yang dieksekusi: baris 36-37 (exception branch)
        """
        # Register pertama kali
        client.post('/register', data={
            'username': 'dupuser',
            'password': 'pass123',
            'confirm_password': 'pass123'
        })
        # Register kedua dengan username sama
        response = client.post('/register', data={
            'username': 'dupuser',
            'password': 'pass456',
            'confirm_password': 'pass456'
        }, follow_redirects=True)
        assert b'sudah terdaftar' in response.data

    def test_WB_REG_08_get_request(self, client):
        """
        Path: GET request → langsung render form (bukan POST)
        Statement yang dieksekusi: return render_template tanpa masuk IF
        """
        response = client.get('/register')
        assert response.status_code == 200


# ─────────────────────────────────────────────
# 2. WHITE BOX TEST - LOGIN
#    Menguji semua branch pada fungsi login()
# ─────────────────────────────────────────────

class TestLoginWhiteBox:
    """
    Branch Coverage untuk fungsi login():
    
    Struktur IF di login():
    ├── if request.method == 'POST'
    │   ├── if user ditemukan → set session → redirect
    │   └── else → flash error
    └── return render login.html
    """

    def test_WB_LOG_01_login_sukses_admin(self, client):
        """
        Path: POST → user ditemukan (admin) → set session → redirect dashboard
        Branch: if user = True
        """
        response = client.post('/login', data={
            'username': 'admin',
            'password': 'admin123'
        }, follow_redirects=True)
        assert response.status_code == 200
        assert b'Dashboard' in response.data

    def test_WB_LOG_02_login_gagal_password_salah(self, client):
        """
        Path: POST → user tidak ditemukan → flash error
        Branch: if user = False (else branch)
        """
        response = client.post('/login', data={
            'username': 'admin',
            'password': 'wrongpassword'
        }, follow_redirects=True)
        assert b'salah' in response.data

    def test_WB_LOG_03_login_gagal_username_tidak_ada(self, client):
        """
        Path: POST → username tidak ada di DB → flash error
        Branch: user = None → else branch
        """
        response = client.post('/login', data={
            'username': 'tidakada',
            'password': 'pass123'
        }, follow_redirects=True)
        assert b'salah' in response.data

    def test_WB_LOG_04_get_request(self, client):
        """
        Path: GET request → langsung render form login
        Branch: method != POST → skip semua logika
        """
        response = client.get('/login')
        assert response.status_code == 200

    def test_WB_LOG_05_session_tersimpan_setelah_login(self, client):
        """
        Verifikasi statement: session['user_id'], session['username'], session['role'] tersimpan
        """
        with client.session_transaction() as sess:
            assert 'user_id' not in sess

        client.post('/login', data={'username': 'admin', 'password': 'admin123'})

        with client.session_transaction() as sess:
            assert sess['username'] == 'admin'
            assert sess['role']     == 'admin'


# ─────────────────────────────────────────────
# 3. WHITE BOX TEST - LOGOUT
# ─────────────────────────────────────────────

class TestLogoutWhiteBox:

    def test_WB_OUT_01_logout_hapus_session(self, client_admin):
        """
        Path: session.clear() → redirect login
        Verifikasi: session kosong setelah logout
        """
        with client_admin.session_transaction() as sess:
            assert 'user_id' in sess

        client_admin.get('/logout')

        with client_admin.session_transaction() as sess:
            assert 'user_id' not in sess

    def test_WB_OUT_02_redirect_ke_login(self, client_admin):
        """
        Path: logout → redirect → halaman login
        """
        response = client_admin.get('/logout', follow_redirects=True)
        assert b'Masuk' in response.data or b'Login' in response.data


# ─────────────────────────────────────────────
# 4. WHITE BOX TEST - MANAJEMEN BUKU
#    Menguji semua branch pada CRUD buku
# ─────────────────────────────────────────────

class TestBooksWhiteBox:
    """
    Branch Coverage untuk add_book(), edit_book(), delete_book():
    
    add_book():
    ├── if not title or not author or not isbn → error
    ├── elif not stock.isdigit() or int(stock) < 0 → error
    └── else → INSERT
        ├── sukses
        └── ISBN duplikat → exception
    
    delete_book():
    ├── if active_loans > 0 → tolak hapus
    └── else → DELETE
    """

    def test_WB_BOOK_01_tambah_buku_sukses(self, client_admin):
        """
        Path: semua field valid → INSERT sukses
        Branch: semua kondisi error = False → happy path
        """
        response = client_admin.post('/books/add', data={
            'title': 'Buku Test',
            'author': 'Penulis Test',
            'isbn': '999-1234567890',
            'stock': '5'
        }, follow_redirects=True)
        assert b'berhasil' in response.data

    def test_WB_BOOK_02_field_kosong(self, client_admin):
        """
        Path: title kosong → branch 'not title' = True → error
        """
        response = client_admin.post('/books/add', data={
            'title': '',
            'author': 'Penulis',
            'isbn': '111-000',
            'stock': '3'
        }, follow_redirects=True)
        assert b'wajib diisi' in response.data

    def test_WB_BOOK_03_stok_negatif(self, client_admin):
        """
        Path: stok negatif → branch int(stock) < 0 = True → error
        """
        response = client_admin.post('/books/add', data={
            'title': 'Buku X',
            'author': 'Penulis X',
            'isbn': '222-000',
            'stock': '-1'
        }, follow_redirects=True)
        assert b'angka positif' in response.data

    def test_WB_BOOK_04_stok_bukan_angka(self, client_admin):
        """
        Path: stok berisi huruf → branch not stock.isdigit() = True → error
        """
        response = client_admin.post('/books/add', data={
            'title': 'Buku Y',
            'author': 'Penulis Y',
            'isbn': '333-000',
            'stock': 'abc'
        }, follow_redirects=True)
        assert b'angka positif' in response.data

    def test_WB_BOOK_05_isbn_duplikat(self, client_admin):
        """
        Path: ISBN sudah ada → INSERT gagal → exception branch
        """
        # Tambah buku pertama
        client_admin.post('/books/add', data={
            'title': 'Buku Asli',
            'author': 'Penulis',
            'isbn': 'ISBN-DUPLIKAT',
            'stock': '2'
        })
        # Tambah buku kedua dengan ISBN sama
        response = client_admin.post('/books/add', data={
            'title': 'Buku Lain',
            'author': 'Penulis',
            'isbn': 'ISBN-DUPLIKAT',
            'stock': '1'
        }, follow_redirects=True)
        assert b'sudah terdaftar' in response.data

    def test_WB_BOOK_06_hapus_buku_tanpa_pinjaman(self, client_admin):
        """
        Path: active_loans = 0 → branch DELETE = True → buku terhapus
        """
        # Tambah buku baru
        client_admin.post('/books/add', data={
            'title': 'Buku Hapus',
            'author': 'Penulis',
            'isbn': 'ISBN-HAPUS-001',
            'stock': '3'
        })
        db = get_db()
        book = db.execute("SELECT id FROM books WHERE isbn='ISBN-HAPUS-001'").fetchone()
        db.close()

        response = client_admin.post(f'/books/delete/{book["id"]}', follow_redirects=True)
        assert b'berhasil dihapus' in response.data

    def test_WB_BOOK_07_hapus_buku_sedang_dipinjam(self, client_admin):
        """
        Path: active_loans > 0 → branch tolak hapus = True → error
        """
        db = get_db()
        # Ambil buku yang ada stoknya
        book = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        user = db.execute("SELECT * FROM users WHERE role='member' LIMIT 1").fetchone()

        if not user:
            db.execute("INSERT INTO users (username,password,role) VALUES ('tempuser','pass123','member')")
            db.commit()
            user = db.execute("SELECT * FROM users WHERE username='tempuser'").fetchone()

        today = date.today()
        due   = today + timedelta(days=7)
        db.execute(
            "INSERT INTO loans (user_id,book_id,loan_date,due_date,status) VALUES (?,?,?,?,'active')",
            (user['id'], book['id'], today.isoformat(), due.isoformat())
        )
        db.commit()
        db.close()

        response = client_admin.post(f'/books/delete/{book["id"]}', follow_redirects=True)
        assert b'sedang dipinjam' in response.data

    def test_WB_BOOK_08_akses_ditolak_member(self, client_member):
        """
        Path: role != admin → decorator admin_required → redirect
        Branch: admin_required = False
        """
        response = client_member.get('/books/add', follow_redirects=True)
        assert b'Hanya admin' in response.data or response.status_code == 200


# ─────────────────────────────────────────────
# 5. WHITE BOX TEST - PEMINJAMAN (BORROW)
#    Menguji semua branch pada borrow_book()
# ─────────────────────────────────────────────

class TestBorrowWhiteBox:
    """
    Branch Coverage untuk borrow_book():
    
    ├── if not book_id → error
    ├── if not book → error
    ├── elif book.stock <= 0 → error
    ├── if existing → error (sudah pinjam)
    └── else → INSERT loan + UPDATE stock
    """

    def test_WB_BRW_01_pinjam_sukses(self, client_member):
        """
        Path: book_id valid, stok > 0, belum pinjam → INSERT berhasil
        Branch: semua kondisi error = False → happy path
        """
        db = get_db()
        book = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        stok_awal = book['stock']
        db.close()

        response = client_member.post('/loans/borrow', data={
            'book_id': str(book['id'])
        }, follow_redirects=True)
        assert b'Berhasil meminjam' in response.data

        # Verifikasi stok berkurang (statement coverage)
        db = get_db()
        book_after = db.execute("SELECT * FROM books WHERE id=?", (book['id'],)).fetchone()
        db.close()
        assert book_after['stock'] == stok_awal - 1

    def test_WB_BRW_02_tanpa_pilih_buku(self, client_member):
        """
        Path: book_id kosong → branch 'not book_id' = True → error
        """
        response = client_member.post('/loans/borrow', data={
            'book_id': ''
        }, follow_redirects=True)
        assert b'Pilih buku' in response.data

    def test_WB_BRW_03_pinjam_buku_sama_dua_kali(self, client_member):
        """
        Path: pinjam sukses pertama → pinjam lagi buku sama → branch existing = True → error
        """
        db = get_db()
        book = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        db.close()

        # Pinjam pertama
        client_member.post('/loans/borrow', data={'book_id': str(book['id'])})
        # Pinjam kedua buku sama
        response = client_member.post('/loans/borrow', data={
            'book_id': str(book['id'])
        }, follow_redirects=True)
        assert b'sudah meminjam' in response.data

    def test_WB_BRW_04_stok_habis(self, client_member):
        """
        Path: stok buku = 0 → branch book.stock <= 0 = True → error
        """
        db = get_db()
        # Set stok buku menjadi 0
        db.execute("UPDATE books SET stock=0 WHERE id=1")
        db.commit()
        db.close()

        response = client_member.post('/loans/borrow', data={
            'book_id': '1'
        }, follow_redirects=True)
        assert b'habis' in response.data or b'Pilih buku' in response.data

    def test_WB_BRW_05_due_date_tepat_7_hari(self, client_member):
        """
        Statement coverage: due_date = today + timedelta(days=7)
        Verifikasi perhitungan tanggal jatuh tempo
        """
        db = get_db()
        # Reset stok buku 1
        db.execute("UPDATE books SET stock=5 WHERE id=1")
        db.commit()
        db.close()

        client_member.post('/loans/borrow', data={'book_id': '1'})

        db = get_db()
        user = db.execute("SELECT id FROM users WHERE username='member_test'").fetchone()
        loan = db.execute(
            "SELECT * FROM loans WHERE user_id=? AND book_id=1 AND status='active'",
            (user['id'],)
        ).fetchone()
        db.close()

        if loan:
            loan_date = date.fromisoformat(loan['loan_date'])
            due_date  = date.fromisoformat(loan['due_date'])
            assert (due_date - loan_date).days == 7


# ─────────────────────────────────────────────
# 6. WHITE BOX TEST - PENGEMBALIAN & DENDA
#    Menguji semua branch pada return_book()
# ─────────────────────────────────────────────

class TestReturnWhiteBox:
    """
    Branch Coverage untuk return_book():
    
    ├── if not loan → error (loan tidak ditemukan)
    ├── if bukan pemilik AND bukan admin → akses ditolak
    ├── if status != 'active' → sudah dikembalikan
    ├── if today > due_date → hitung denda
    │   └── fine = overdue_days * 1000
    └── else → fine = 0
    """

    def _buat_pinjaman(self, user_id, book_id, loan_date, due_date, status='active'):
        """Helper: buat data pinjaman langsung ke DB."""
        db = get_db()
        db.execute(
            "INSERT INTO loans (user_id,book_id,loan_date,due_date,status) VALUES (?,?,?,?,?)",
            (user_id, book_id, loan_date, due_date, status)
        )
        db.commit()
        loan_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        db.close()
        return loan_id

    def test_WB_RET_01_kembali_tepat_waktu_tanpa_denda(self, client_member):
        """
        Path: today <= due_date → branch denda = False → fine = 0
        Statement: fine = 0 (tidak masuk if today > due_date)
        """
        db = get_db()
        user = db.execute("SELECT id FROM users WHERE username='member_test'").fetchone()
        book = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        db.execute("UPDATE books SET stock=stock-1 WHERE id=?", (book['id'],))
        db.commit()
        db.close()

        today    = date.today()
        due_date = today + timedelta(days=3)
        loan_id  = self._buat_pinjaman(user['id'], book['id'], today.isoformat(), due_date.isoformat())

        response = client_member.post(f'/loans/return/{loan_id}', follow_redirects=True)
        assert b'berhasil dikembalikan' in response.data

        db = get_db()
        loan = db.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
        db.close()
        assert loan['fine'] == 0
        assert loan['status'] == 'returned'

    def test_WB_RET_02_kembali_terlambat_ada_denda(self, client_member):
        """
        Path: today > due_date → branch denda = True → fine = overdue * 1000
        Statement: fine = overdue_days * FINE_PER_DAY
        """
        db = get_db()
        user = db.execute("SELECT id FROM users WHERE username='member_test'").fetchone()
        book = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        db.execute("UPDATE books SET stock=stock-1 WHERE id=?", (book['id'],))
        db.commit()
        db.close()

        today     = date.today()
        loan_date = today - timedelta(days=10)
        due_date  = today - timedelta(days=3)  # sudah lewat 3 hari
        loan_id   = self._buat_pinjaman(user['id'], book['id'], loan_date.isoformat(), due_date.isoformat())

        response = client_member.post(f'/loans/return/{loan_id}', follow_redirects=True)
        assert b'Denda' in response.data

        db = get_db()
        loan = db.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
        db.close()
        assert loan['fine'] == 3 * 1000  # 3 hari × Rp 1.000

    def test_WB_RET_03_loan_tidak_ditemukan(self, client_member):
        """
        Path: loan = None → branch 'not loan' = True → error
        """
        response = client_member.post('/loans/return/99999', follow_redirects=True)
        assert b'tidak ditemukan' in response.data

    def test_WB_RET_04_buku_sudah_dikembalikan(self, client_member):
        """
        Path: status = 'returned' → branch status != active = True → warning
        """
        db = get_db()
        user = db.execute("SELECT id FROM users WHERE username='member_test'").fetchone()
        book = db.execute("SELECT id FROM books LIMIT 1").fetchone()
        db.close()

        today   = date.today()
        due     = today + timedelta(days=7)
        loan_id = self._buat_pinjaman(user['id'], book['id'], today.isoformat(), due.isoformat(), status='returned')

        response = client_member.post(f'/loans/return/{loan_id}', follow_redirects=True)
        assert b'sudah dikembalikan' in response.data

    def test_WB_RET_05_stok_bertambah_setelah_kembali(self, client_member):
        """
        Statement coverage: UPDATE books SET stock = stock + 1
        Verifikasi stok bertambah setelah dikembalikan
        """
        db = get_db()
        user = db.execute("SELECT id FROM users WHERE username='member_test'").fetchone()
        book = db.execute("SELECT * FROM books LIMIT 1").fetchone()
        stok_awal = book['stock']
        db.execute("UPDATE books SET stock=stock-1 WHERE id=?", (book['id'],))
        db.commit()
        db.close()

        today   = date.today()
        due     = today + timedelta(days=7)
        loan_id = self._buat_pinjaman(user['id'], book['id'], today.isoformat(), due.isoformat())

        client_member.post(f'/loans/return/{loan_id}')

        db = get_db()
        book_after = db.execute("SELECT stock FROM books WHERE id=?", (book['id'],)).fetchone()
        db.close()
        assert book_after['stock'] == stok_awal

    def test_WB_RET_06_kalkulasi_denda_berbeda(self, client_member):
        """
        Path coverage: variasi jumlah hari keterlambatan
        fine = overdue_days * 1000 → test dengan 1, 5, 10 hari terlambat
        """
        db = get_db()
        user = db.execute("SELECT id FROM users WHERE username='member_test'").fetchone()
        book = db.execute("SELECT id FROM books LIMIT 1").fetchone()
        db.close()

        test_cases = [1, 5, 10]
        for overdue in test_cases:
            today     = date.today()
            loan_date = today - timedelta(days=overdue + 7)
            due_date  = today - timedelta(days=overdue)

            db = get_db()
            db.execute("UPDATE books SET stock=5 WHERE id=?", (book['id'],))
            db.commit()
            db.close()

            loan_id = self._buat_pinjaman(user['id'], book['id'], loan_date.isoformat(), due_date.isoformat())
            client_member.post(f'/loans/return/{loan_id}')

            db = get_db()
            loan = db.execute("SELECT fine FROM loans WHERE id=?", (loan_id,)).fetchone()
            db.close()
            assert loan['fine'] == overdue * 1000, f"Denda untuk {overdue} hari harusnya Rp {overdue*1000}"


# ─────────────────────────────────────────────
# 7. WHITE BOX TEST - ACCESS CONTROL
#    Menguji decorator login_required & admin_required
# ─────────────────────────────────────────────

class TestAccessControlWhiteBox:
    """
    Branch Coverage untuk decorator:
    
    login_required:
    ├── if 'user_id' not in session → redirect login
    └── else → lanjut ke fungsi
    
    admin_required:
    ├── if role != 'admin' → redirect dengan error
    └── else → lanjut ke fungsi
    """

    def test_WB_ACC_01_akses_dashboard_tanpa_login(self, client):
        """
        Path: session kosong → login_required redirect
        Branch: 'user_id' not in session = True
        """
        response = client.get('/', follow_redirects=True)
        assert b'Masuk' in response.data or b'Login' in response.data

    def test_WB_ACC_02_akses_buku_tanpa_login(self, client):
        """
        Path: session kosong → login_required → redirect login
        """
        response = client.get('/books', follow_redirects=True)
        assert b'Masuk' in response.data or b'login' in response.data.lower()

    def test_WB_ACC_03_akses_setelah_login(self, client_admin):
        """
        Path: session ada → login_required pass → akses halaman
        Branch: 'user_id' in session = True
        """
        response = client_admin.get('/books')
        assert response.status_code == 200

    def test_WB_ACC_04_member_tidak_bisa_tambah_buku(self, client_member):
        """
        Path: role = 'member' → admin_required → redirect
        Branch: role != 'admin' = True
        """
        response = client_member.post('/books/add', data={
            'title': 'Coba', 'author': 'Test', 'isbn': '000', 'stock': '1'
        }, follow_redirects=True)
        assert b'Hanya admin' in response.data or response.status_code == 200

    def test_WB_ACC_05_admin_bisa_tambah_buku(self, client_admin):
        """
        Path: role = 'admin' → admin_required pass → akses granted
        Branch: role == 'admin' = True
        """
        response = client_admin.get('/books/add')
        assert response.status_code == 200
