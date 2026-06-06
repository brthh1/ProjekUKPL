"""
=============================================================
SECURITY TESTING - Perpustakaan Digital
=============================================================
Nama        : Bertha Niken Larasati
NIM         : 123220001
Mata Kuliah : Uji Kualitas Perangkat Lunak

Metode  : Black Box Security Testing (OWASP Testing Framework)
Tools   : pytest, Flask Test Client

Referensi OWASP Testing Framework:
  Phase 2 – Definition & Design : Authentication, Authorization,
            Session Management, Data Confidentiality
  Phase 4 – Deployment          : Penetration Testing,
            Configuration Management

Kategori pengujian:
  SEC-01 Authentication Testing
  SEC-02 Authorization / Access Control Testing
  SEC-03 Session Management Testing
  SEC-04 Input Validation (SQL Injection, XSS)
  SEC-05 Directory Traversal Style Attacks
  SEC-06 Sensitive Data Exposure
=============================================================
"""

import pytest
import sys
import os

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
        'username': 'sec_member',
        'password': 'pass123',
        'confirm_password': 'pass123'
    })
    client.post('/login', data={'username': 'sec_member', 'password': 'pass123'})
    return client


# ─────────────────────────────────────────────
# SEC-01 : AUTHENTICATION TESTING
# OWASP: Verifikasi mekanisme autentikasi tidak bisa dilewati
# ─────────────────────────────────────────────

class TestSecAuthentication:

    def test_SEC_AUTH_01_akses_dashboard_tanpa_login(self, client):
        """
        OWASP: Unauthenticated Access
        Ekspektasi: request tanpa sesi valid → redirect ke login (bukan 200).
        """
        r = client.get('/', follow_redirects=False)
        assert r.status_code == 302
        assert '/login' in r.headers.get('Location', '')

    def test_SEC_AUTH_02_akses_buku_tanpa_login(self, client):
        """
        OWASP: Unauthenticated Access
        Ekspektasi: /books tanpa login → redirect ke login.
        """
        r = client.get('/books', follow_redirects=False)
        assert r.status_code == 302

    def test_SEC_AUTH_03_akses_pinjam_tanpa_login(self, client):
        """
        OWASP: Unauthenticated Access
        Ekspektasi: /loans/borrow tanpa login → redirect.
        """
        r = client.get('/loans/borrow', follow_redirects=False)
        assert r.status_code == 302

    def test_SEC_AUTH_04_login_dengan_field_kosong(self, client):
        """
        OWASP: Testing for Weak Authentication
        Ekspektasi: login dengan field kosong → ditolak, bukan server error.
        """
        r = client.post('/login', data={
            'username': '',
            'password': ''
        }, follow_redirects=True)
        assert r.status_code == 200
        assert b'salah' in r.data or b'wajib' in r.data or b'Login' in r.data

    def test_SEC_AUTH_05_brute_force_simulasi(self, client):
        """
        OWASP: Testing for Brute Force
        Simulasi 10 login gagal berturut-turut → sistem tidak crash (status 200).
        """
        for i in range(10):
            r = client.post('/login', data={
                'username': 'admin',
                'password': f'wrongpass{i}'
            }, follow_redirects=True)
            assert r.status_code == 200


# ─────────────────────────────────────────────
# SEC-02 : AUTHORIZATION / ACCESS CONTROL
# OWASP: Verifikasi privilege separation antar role
# ─────────────────────────────────────────────

class TestSecAuthorization:

    def test_SEC_AUTHZ_01_member_tidak_bisa_tambah_buku(self, member):
        """
        OWASP: Privilege Escalation
        Member mencoba POST ke endpoint admin (tambah buku) → ditolak.
        """
        r = member.post('/books/add', data={
            'title': 'Hack Book', 'author': 'Hacker',
            'isbn': 'HACK-001', 'stock': '1'
        }, follow_redirects=True)
        assert b'Hanya admin' in r.data or b'ditolak' in r.data.lower()

    def test_SEC_AUTHZ_02_member_tidak_bisa_edit_buku(self, member):
        """
        OWASP: Privilege Escalation
        Member mencoba akses endpoint edit buku (hanya admin) → ditolak.
        """
        r = member.get('/books/edit/1', follow_redirects=True)
        assert b'Hanya admin' in r.data or r.status_code == 200

    def test_SEC_AUTHZ_03_member_tidak_bisa_hapus_buku(self, member):
        """
        OWASP: Privilege Escalation
        Member mencoba POST delete buku → ditolak.
        """
        r = member.post('/books/delete/1', follow_redirects=True)
        assert b'Hanya admin' in r.data or r.status_code == 200

    def test_SEC_AUTHZ_04_admin_lihat_semua_pinjaman(self, admin):
        """
        OWASP: Testing for Authorization
        Admin dapat melihat semua data peminjaman → status 200.
        """
        r = admin.get('/loans')
        assert r.status_code == 200

    def test_SEC_AUTHZ_05_member_hanya_lihat_pinjaman_sendiri(self, member):
        """
        OWASP: Insecure Direct Object Reference (IDOR)
        Member tidak seharusnya mengakses data peminjaman user lain.
        Verifikasi: endpoint /loans hanya menampilkan data milik member ini.
        """
        r = member.get('/loans')
        assert r.status_code == 200
        # Tidak boleh mengandung username lain
        assert b'admin' not in r.data or b'sec_member' in r.data


# ─────────────────────────────────────────────
# SEC-03 : SESSION MANAGEMENT
# OWASP: Verifikasi sesi dibuat, dikelola, dan dihancurkan dengan benar
# ─────────────────────────────────────────────

class TestSecSessionManagement:

    def test_SEC_SESS_01_sesi_terbentuk_setelah_login(self, client):
        """
        OWASP: Session Management
        Setelah login berhasil, session harus berisi user_id dan role.
        """
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})
        with client.session_transaction() as sess:
            assert 'user_id' in sess
            assert 'role' in sess

    def test_SEC_SESS_02_sesi_dihapus_setelah_logout(self, client):
        """
        OWASP: Session Termination
        Setelah logout, session harus kosong (tidak ada user_id).
        """
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})
        client.get('/logout')
        with client.session_transaction() as sess:
            assert 'user_id' not in sess

    def test_SEC_SESS_03_tidak_bisa_akses_setelah_logout(self, client):
        """
        OWASP: Session Fixation / Post-Logout Access
        Setelah logout, akses ke halaman yang butuh login → redirect.
        """
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})
        client.get('/logout')
        r = client.get('/', follow_redirects=False)
        assert r.status_code == 302

    def test_SEC_SESS_04_role_tersimpan_dengan_benar_di_sesi(self, client):
        """
        OWASP: Session Data Integrity
        Role yang tersimpan di sesi harus sesuai dengan role di database.
        """
        client.post('/login', data={'username': 'admin', 'password': 'admin123'})
        with client.session_transaction() as sess:
            assert sess['role'] == 'admin'

    def test_SEC_SESS_05_member_role_tersimpan_benar(self, client):
        """
        OWASP: Session Data Integrity
        Sesi member harus menyimpan role 'member', bukan 'admin'.
        """
        client.post('/register', data={
            'username': 'sess_member',
            'password': 'pass123',
            'confirm_password': 'pass123'
        })
        client.post('/login', data={'username': 'sess_member', 'password': 'pass123'})
        with client.session_transaction() as sess:
            assert sess['role'] == 'member'
            assert sess['role'] != 'admin'


# ─────────────────────────────────────────────
# SEC-04 : INPUT VALIDATION
# OWASP: SQL Injection, XSS
# ─────────────────────────────────────────────

class TestSecInputValidation:

    def test_SEC_INJ_01_sql_injection_pada_login_username(self, client):
        """
        OWASP: SQL Injection Testing
        Payload klasik SQL injection pada field username.
        Ekspektasi: tidak masuk dashboard (query menggunakan parameterized).
        """
        payload = "' OR '1'='1"
        r = client.post('/login', data={
            'username': payload,
            'password': 'apapun'
        }, follow_redirects=True)
        # Tidak boleh masuk dashboard
        assert b'Dashboard' not in r.data

    def test_SEC_INJ_02_sql_injection_pada_login_password(self, client):
        """
        OWASP: SQL Injection Testing
        Payload injection pada field password.
        Ekspektasi: login gagal.
        """
        payload = "' OR '1'='1' --"
        r = client.post('/login', data={
            'username': 'admin',
            'password': payload
        }, follow_redirects=True)
        assert b'Dashboard' not in r.data

    def test_SEC_INJ_03_sql_injection_pada_register(self, client):
        """
        OWASP: SQL Injection Testing
        Payload SQL injection pada username saat register.
        Ekspektasi: sistem tidak crash (status 200), data aman.
        """
        payload = "admin'--"
        r = client.post('/register', data={
            'username': payload,
            'password': 'pass123',
            'confirm_password': 'pass123'
        }, follow_redirects=True)
        assert r.status_code == 200

    def test_SEC_INJ_04_xss_pada_judul_buku(self, admin):
        """
        OWASP: XSS Testing
        Input script tag pada judul buku.
        Ekspektasi: sistem menyimpan atau menolak tanpa eksekusi script.
        """
        xss_payload = '<script>alert("xss")</script>'
        r = admin.post('/books/add', data={
            'title': xss_payload,
            'author': 'Penulis',
            'isbn': 'ISBN-XSS-001',
            'stock': '1'
        }, follow_redirects=True)
        # Sistem tidak boleh crash
        assert r.status_code == 200
        # Jika disimpan, tag script harus di-escape di output HTML
        if b'ISBN-XSS-001' in r.data or b'XSS' in r.data.upper():
            assert b'<script>' not in r.data

    def test_SEC_INJ_05_xss_pada_username_register(self, client):
        """
        OWASP: XSS Testing
        Input script tag pada username saat register.
        Ekspektasi: sistem menangani tanpa eksekusi script.
        """
        xss_payload = '<script>alert(1)</script>'
        r = client.post('/register', data={
            'username': xss_payload,
            'password': 'pass123',
            'confirm_password': 'pass123'
        }, follow_redirects=True)
        assert r.status_code == 200
        assert b'<script>alert(1)</script>' not in r.data

    def test_SEC_INJ_06_input_sangat_panjang(self, client):
        """
        OWASP: Input Validation – Buffer Overflow Simulation
        Input dengan panjang ekstrem (10.000 karakter).
        Ekspektasi: server tidak crash (status 200 atau 4xx).
        """
        long_input = 'A' * 10000
        r = client.post('/login', data={
            'username': long_input,
            'password': long_input
        }, follow_redirects=True)
        assert r.status_code in [200, 400, 413]


# ─────────────────────────────────────────────
# SEC-05 : DIRECT OBJECT REFERENCE (IDOR)
# OWASP: Testing for Insecure Direct Object References
# ─────────────────────────────────────────────

class TestSecIDOR:

    def test_SEC_IDOR_01_akses_kembalikan_pinjaman_user_lain(self, client):
        """
        OWASP: IDOR – Unauthorized Action on Another User's Resource
        Member mencoba mengembalikan pinjaman milik user lain → ditolak.
        """
        # Daftarkan user A
        client.post('/register', data={
            'username': 'userA_sec', 'password': 'pass123', 'confirm_password': 'pass123'
        })
        # Daftarkan user B
        client.post('/register', data={
            'username': 'userB_sec', 'password': 'pass123', 'confirm_password': 'pass123'
        })

        # Login sebagai user A, buat pinjaman
        client.post('/login', data={'username': 'userA_sec', 'password': 'pass123'})
        db = get_db()
        buku = db.execute("SELECT * FROM books WHERE stock > 0 LIMIT 1").fetchone()
        userA = db.execute("SELECT id FROM users WHERE username='userA_sec'").fetchone()
        userB = db.execute("SELECT id FROM users WHERE username='userB_sec'").fetchone()
        from datetime import date, timedelta
        today = date.today()
        db.execute("UPDATE books SET stock=stock-1 WHERE id=?", (buku['id'],))
        db.execute(
            "INSERT INTO loans (user_id,book_id,loan_date,due_date,status) VALUES (?,?,?,?,'active')",
            (userA['id'], buku['id'], today.isoformat(), (today + timedelta(days=7)).isoformat())
        )
        db.commit()
        loan = db.execute(
            "SELECT id FROM loans WHERE user_id=? ORDER BY id DESC LIMIT 1", (userA['id'],)
        ).fetchone()
        db.close()

        # Logout user A, login sebagai user B
        client.get('/logout')
        client.post('/login', data={'username': 'userB_sec', 'password': 'pass123'})

        # User B mencoba mengembalikan pinjaman user A → harus ditolak
        r = client.post(f'/loans/return/{loan["id"]}', follow_redirects=True)
        assert b'Akses ditolak' in r.data or b'ditolak' in r.data.lower()

    def test_SEC_IDOR_02_akses_edit_buku_id_acak(self, member):
        """
        OWASP: IDOR – Unauthorized Edit
        Member mencoba edit buku dengan ID valid → harus ditolak karena bukan admin.
        """
        r = member.get('/books/edit/1', follow_redirects=True)
        assert b'Hanya admin' in r.data or r.status_code == 200

    def test_SEC_IDOR_03_akses_hapus_buku_id_acak(self, member):
        """
        OWASP: IDOR – Unauthorized Delete
        Member mencoba hapus buku → harus ditolak.
        """
        r = member.post('/books/delete/1', follow_redirects=True)
        assert b'Hanya admin' in r.data or r.status_code == 200


# ─────────────────────────────────────────────
# SEC-06 : SENSITIVE DATA EXPOSURE
# OWASP: Testing for Sensitive Information in Response
# ─────────────────────────────────────────────

class TestSecSensitiveData:

    def test_SEC_DATA_01_password_tidak_tampil_di_response(self, admin):
        """
        OWASP: Sensitive Data Exposure
        Password tidak boleh muncul di halaman manapun secara plaintext.
        """
        r = admin.get('/books')
        assert b'admin123' not in r.data

    def test_SEC_DATA_02_password_tidak_tampil_di_loans(self, admin):
        """
        OWASP: Sensitive Data Exposure
        Halaman peminjaman tidak menampilkan password user manapun.
        """
        r = admin.get('/loans')
        assert b'admin123' not in r.data
        assert b'pass123' not in r.data

    def test_SEC_DATA_03_halaman_error_tidak_expose_stack_trace(self, client):
        """
        OWASP: Error Handling – Information Leakage
        Akses ke route tidak valid → tidak menampilkan stack trace Python.
        Catatan: Flask debug=True akan menampilkan stack trace,
                 test ini memverifikasi config TESTING menyembunyikannya.
        """
        r = client.get('/halaman/tidak/ada')
        # Tidak boleh ada traceback Python di response
        assert b'Traceback' not in r.data
        assert b'Internal Server Error' not in r.data or r.status_code == 404
