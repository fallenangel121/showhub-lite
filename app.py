from flask import Flask, render_template, request, redirect, url_for, session
from database import get_db, init_db, hash_password, verify_password

app = Flask(__name__)
app.secret_key = 'dev-secret-key-change-in-production'


@app.route('/')
def index():
    conn = get_db()
    shows = conn.execute('SELECT * FROM shows ORDER BY title').fetchall()
    conn.close()
    return render_template('index.html', shows=shows)


@app.route('/show/<int:show_id>')
def show_detail(show_id):
    conn = get_db()
    show = conn.execute('SELECT * FROM shows WHERE id = ?', (show_id,)).fetchone()
    reviews = conn.execute('''
        SELECT reviews.*, users.username 
        FROM reviews 
        JOIN users ON reviews.user_id = users.id 
        WHERE reviews.show_id = ?
    ''', (show_id,)).fetchall()
    conn.close()
    return render_template('show_detail.html', show=show, reviews=reviews)


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
