from flask import Blueprint, request, session, redirect, url_for, render_template, flash
from database import get_db
from datetime import date, timedelta
from routes.books import login_required, admin_required

loans_bp = Blueprint('loans', __name__)

FINE_PER_DAY = 1000  # Rp 1.000 per hari keterlambatan
LOAN_DAYS    = 7     # durasi peminjaman default


@loans_bp.route('/loans')
@login_required
def list_loans():
    db = get_db()
    if session.get('role') == 'admin':
        loans = db.execute('''
            SELECT l.*, u.username, b.title
            FROM loans l
            JOIN users u ON l.user_id = u.id
            JOIN books b ON l.book_id = b.id
            ORDER BY l.loan_date DESC
        ''').fetchall()
    else:
        loans = db.execute('''
            SELECT l.*, u.username, b.title
            FROM loans l
            JOIN users u ON l.user_id = u.id
            JOIN books b ON l.book_id = b.id
            WHERE l.user_id = ?
            ORDER BY l.loan_date DESC
        ''', (session['user_id'],)).fetchall()
    db.close()
    return render_template('loans.html', loans=loans, today=date.today().isoformat())


@loans_bp.route('/loans/borrow', methods=['GET', 'POST'])
@login_required
def borrow_book():
    db = get_db()
    books = db.execute("SELECT * FROM books WHERE stock > 0 ORDER BY title").fetchall()

    if request.method == 'POST':
        book_id = request.form.get('book_id')

        if not book_id:
            flash('Pilih buku terlebih dahulu.', 'danger')
        else:
            book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()

            if not book:
                flash('Buku tidak ditemukan.', 'danger')
            elif book['stock'] <= 0:
                flash('Stok buku habis.', 'danger')
            else:
                # Cek apakah user sudah meminjam buku yang sama
                existing = db.execute(
                    "SELECT * FROM loans WHERE user_id = ? AND book_id = ? AND status = 'active'",
                    (session['user_id'], book_id)
                ).fetchone()

                if existing:
                    flash('Kamu sudah meminjam buku ini.', 'warning')
                else:
                    today    = date.today()
                    due_date = today + timedelta(days=LOAN_DAYS)
                    db.execute(
                        "INSERT INTO loans (user_id, book_id, loan_date, due_date) VALUES (?, ?, ?, ?)",
                        (session['user_id'], book_id, today.isoformat(), due_date.isoformat())
                    )
                    db.execute("UPDATE books SET stock = stock - 1 WHERE id = ?", (book_id,))
                    db.commit()
                    flash(f'Berhasil meminjam "{book["title"]}". Dikembalikan sebelum {due_date}.', 'success')
                    db.close()
                    return redirect(url_for('loans.list_loans'))

    db.close()
    return render_template('borrow.html', books=books)


@loans_bp.route('/loans/return/<int:loan_id>', methods=['POST'])
@login_required
def return_book(loan_id):
    db = get_db()
    loan = db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()

    if not loan:
        flash('Data peminjaman tidak ditemukan.', 'danger')
        db.close()
        return redirect(url_for('loans.list_loans'))

    # Hanya pemilik atau admin yang bisa kembalikan
    if loan['user_id'] != session['user_id'] and session.get('role') != 'admin':
        flash('Akses ditolak.', 'danger')
        db.close()
        return redirect(url_for('loans.list_loans'))

    if loan['status'] != 'active':
        flash('Buku sudah dikembalikan.', 'warning')
        db.close()
        return redirect(url_for('loans.list_loans'))

    today     = date.today()
    due_date  = date.fromisoformat(loan['due_date'])
    fine      = 0

    if today > due_date:
        overdue_days = (today - due_date).days
        fine = overdue_days * FINE_PER_DAY

    db.execute(
        "UPDATE loans SET return_date=?, fine=?, status='returned' WHERE id=?",
        (today.isoformat(), fine, loan_id)
    )
    db.execute("UPDATE books SET stock = stock + 1 WHERE id = ?", (loan['book_id'],))
    db.commit()
    db.close()

    if fine > 0:
        flash(f'Buku dikembalikan. Denda keterlambatan: Rp {fine:,.0f}', 'warning')
    else:
        flash('Buku berhasil dikembalikan. Terima kasih!', 'success')

    return redirect(url_for('loans.list_loans'))
