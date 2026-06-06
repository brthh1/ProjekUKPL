from flask import Blueprint, request, session, redirect, url_for, render_template, flash
from database import get_db
from functools import wraps

books_bp = Blueprint('books', __name__)

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Silakan login terlebih dahulu.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'admin':
            flash('Akses ditolak. Hanya admin yang bisa melakukan ini.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated


@books_bp.route('/books')
@login_required
def list_books():
    db = get_db()
    books = db.execute("SELECT * FROM books ORDER BY title").fetchall()
    db.close()
    return render_template('books.html', books=books)


@books_bp.route('/books/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_book():
    if request.method == 'POST':
        title  = request.form.get('title', '').strip()
        author = request.form.get('author', '').strip()
        isbn   = request.form.get('isbn', '').strip()
        stock  = request.form.get('stock', '0').strip()

        error = None
        if not title or not author or not isbn:
            error = 'Semua field wajib diisi.'
        elif not stock.isdigit() or int(stock) < 0:
            error = 'Stok harus berupa angka positif.'

        if error:
            flash(error, 'danger')
            return render_template('book_form.html', action='Tambah', book=None)

        db = get_db()
        try:
            db.execute(
                "INSERT INTO books (title, author, isbn, stock) VALUES (?, ?, ?, ?)",
                (title, author, isbn, int(stock))
            )
            db.commit()
            flash('Buku berhasil ditambahkan.', 'success')
            return redirect(url_for('books.list_books'))
        except Exception:
            flash('ISBN sudah terdaftar.', 'danger')
        finally:
            db.close()

    return render_template('book_form.html', action='Tambah', book=None)


@books_bp.route('/books/edit/<int:book_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_book(book_id):
    db = get_db()
    book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if not book:
        db.close()
        flash('Buku tidak ditemukan.', 'danger')
        return redirect(url_for('books.list_books'))

    if request.method == 'POST':
        title  = request.form.get('title', '').strip()
        author = request.form.get('author', '').strip()
        isbn   = request.form.get('isbn', '').strip()
        stock  = request.form.get('stock', '0').strip()

        error = None
        if not title or not author or not isbn:
            error = 'Semua field wajib diisi.'
        elif not stock.isdigit() or int(stock) < 0:
            error = 'Stok harus berupa angka positif.'

        if error:
            flash(error, 'danger')
        else:
            try:
                db.execute(
                    "UPDATE books SET title=?, author=?, isbn=?, stock=? WHERE id=?",
                    (title, author, isbn, int(stock), book_id)
                )
                db.commit()
                flash('Buku berhasil diperbarui.', 'success')
                return redirect(url_for('books.list_books'))
            except Exception:
                flash('ISBN sudah digunakan buku lain.', 'danger')

    db.close()
    return render_template('book_form.html', action='Edit', book=book)


@books_bp.route('/books/delete/<int:book_id>', methods=['POST'])
@login_required
@admin_required
def delete_book(book_id):
    db = get_db()
    active = db.execute(
        "SELECT COUNT(*) FROM loans WHERE book_id = ? AND status = 'active'",
        (book_id,)
    ).fetchone()[0]

    if active > 0:
        flash('Tidak bisa hapus buku yang sedang dipinjam.', 'danger')
    else:
        db.execute("DELETE FROM books WHERE id = ?", (book_id,))
        db.commit()
        flash('Buku berhasil dihapus.', 'success')

    db.close()
    return redirect(url_for('books.list_books'))
