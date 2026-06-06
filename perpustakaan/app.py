from flask import Flask, render_template, session, redirect, url_for
from database import init_db, get_db
from routes.auth  import auth_bp
from routes.books import books_bp
from routes.loans import loans_bp

app = Flask(__name__)
app.secret_key = 'perpustakaan-secret-key-2024'

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(books_bp)
app.register_blueprint(loans_bp)

@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    db = get_db()
    total_books  = db.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    total_users  = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    active_loans = db.execute("SELECT COUNT(*) FROM loans WHERE status='active'").fetchone()[0]

    recent_loans = db.execute('''
        SELECT l.*, u.username, b.title
        FROM loans l
        JOIN users u ON l.user_id = u.id
        JOIN books b ON l.book_id = b.id
        ORDER BY l.loan_date DESC LIMIT 5
    ''').fetchall()
    db.close()

    return render_template('index.html',
        total_books=total_books,
        total_users=total_users,
        active_loans=active_loans,
        recent_loans=recent_loans
    )

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
