# 📚 Perpustakaan - Sistem Manajemen Perpustakaan

Aplikasi web sistem manajemen perpustakaan berbasis Flask (Python) + SQLite dengan fitur peminjaman buku dan manajemen koleksi.

---

## 📁 Struktur Proyek

```
perpustakaan/
├── app.py              # Aplikasi utama (routes & logic)
├── database.py         # Model database & inisialisasi
├── library.db          # Database SQLite
├── routes/             # Blueprint routes (modular)
│   ├── auth.py         # Autentikasi (login, register, logout)
│   ├── books.py        # Manajemen buku (CRUD)
│   └── loans.py        # Manajemen peminjaman
├── templates/          # HTML templates (Jinja2)
│   ├── base.html
│   ├── index.html
│   ├── books.html
│   ├── book_form.html
│   ├── borrow.html
│   ├── loans.html
│   ├── login.html
│   └── register.html
└── tests/
    ├── conftest.py         # Konfigurasi pytest (reset DB)
    ├── test_whitebox.py    # White Box Testing (39 kasus)
    ├── test_blackbox.py    # Black Box Testing (39 kasus)
    ├── test_security.py    # Security Testing (27 kasus)
    ├── test_integration.py # Integration Testing (16 kasus)
    ├── test_load.py        # Load Testing (8 kasus)
    └── test_stress.py      # Stress Testing (6 kasus)
```

---

## 🚀 Cara Menjalankan

### 1. Install dependensi

```bash
pip install flask
```

### 2. Jalankan aplikasi

```bash
cd perpustakaan
python app.py
```

Buka: [http://localhost:5000](http://localhost:5000)

### Akun default:

| Role    | Username | Password  |
|---------|----------|-----------|
| Admin   | admin    | admin123  |
| Member  | (daftar sendiri) | - |

---

## 🧪 Menjalankan Testing

### Unit Test, Black Box, Security & Integration

```bash
# Semua test sekaligus
pytest tests/ -v

# Per kategori
pytest tests/test_whitebox.py -v       # White Box
pytest tests/test_blackbox.py -v       # Black Box
pytest tests/test_security.py -v       # Security
pytest tests/test_integration.py -v    # Integration
pytest tests/test_load.py -v           # Load Test
pytest tests/test_stress.py -v         # Stress Test

# Dengan laporan coverage
pip install pytest-cov
pytest tests/ --cov=. --cov-report=html
```

---

## 🔑 Fitur Aplikasi

| Fitur                    | Member | Admin |
|--------------------------|--------|-------|
| Lihat daftar buku        | ✅     | ✅    |
| Pinjam buku              | ✅     | -     |
| Kembalikan buku          | ✅     | -     |
| Riwayat peminjaman       | ✅     | ✅    |
| Tambah / edit buku       | -      | ✅    |
| Hapus buku               | -      | ✅    |
| Dashboard statistik      | ✅     | ✅    |
| Register & login         | ✅     | ✅    |

---

## 🧪 Ringkasan Test Cases

| Jenis Testing       | Jumlah Kasus | File                  |
|---------------------|--------------|-----------------------|
| White Box (Unit)    | 39           | test_whitebox.py      |
| Black Box           | 39           | test_blackbox.py      |
| Security            | 27           | test_security.py      |
| Integration         | 16           | test_integration.py   |
| Load Testing        | 8            | test_load.py          |
| Stress Testing      | 6            | test_stress.py        |
| **Total**           | **135**      |                       |

---

## 🛠️ Teknologi

- **Backend**: Python, Flask, SQLite
- **Frontend**: HTML, Jinja2
- **Testing**: pytest, pytest-cov
