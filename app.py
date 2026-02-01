from flask import Flask, render_template, request, redirect, url_for, session, flash
from typing import Any
import sqlite3
from database import get_db, init_db, hash_password, verify_password

app = Flask(__name__)
app.secret_key = 'dev-secret-key-change-in-production'


@app.route('/')
def index() -> str:
    conn = get_db()
    shows = conn.execute('SELECT * FROM shows ORDER BY title').fetchall()
    conn.close()
    return render_template('index.html', shows=shows)


@app.route('/search')
def search() -> str:
    query = request.args.get('q', '').strip()
    conn = get_db()
    
    if query:
        shows = conn.execute(
            'SELECT * FROM shows WHERE title LIKE ? OR genre LIKE ? ORDER BY title',
            (f'%{query}%', f'%{query}%')
        ).fetchall()
    else:
        shows = []
    
    conn.close()
    return render_template('search.html', shows=shows, query=query)


@app.route('/show/<int:show_id>')
def show_detail(show_id: int) -> str:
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


@app.route('/register', methods=['GET', 'POST'])
def register() -> Any:
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db()
        try:
            conn.execute('INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)',
                        (username, email, hash_password(password)))
            conn.commit()
            conn.close()
            flash('Registration successful! Please login.')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            conn.close()
            flash('Username or email already exists')
            return render_template('register.html')
    
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login() -> Any:
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        conn.close()
        
        if user and verify_password(password, user['password_hash']):
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash('Login successful!')
            return redirect(url_for('index'))
        
        flash('Invalid credentials')
        return render_template('login.html')
    
    return render_template('login.html')


@app.route('/logout')
def logout() -> Any:
    session.clear()
    flash('Logged out successfully')
    return redirect(url_for('index'))


@app.route('/profile/<username>')
def profile(username: str) -> str:
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    
    if not user:
        conn.close()
        return redirect(url_for('index'))
    
    reviews = conn.execute('''
        SELECT reviews.*, shows.title as show_title
        FROM reviews
        JOIN shows ON reviews.show_id = shows.id
        WHERE reviews.user_id = ?
        ORDER BY reviews.id DESC
    ''', (user['id'],)).fetchall()
    
    conn.close()
    return render_template('profile.html', user=user, reviews=reviews)


@app.route('/add_review/<int:show_id>', methods=['POST'])
def add_review(show_id: int) -> Any:
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    rating = int(request.form['rating'])
    comment = request.form.get('comment', '')
    
    conn = get_db()
    try:
        conn.execute('INSERT INTO reviews (user_id, show_id, rating, comment) VALUES (?, ?, ?, ?)',
                    (session['user_id'], show_id, rating, comment))
        conn.commit()
        flash('Review added successfully!')
    except sqlite3.IntegrityError:
        flash('You have already reviewed this show')
    conn.close()
    
    return redirect(url_for('show_detail', show_id=show_id))


@app.route('/delete_review/<int:review_id>', methods=['POST'])
def delete_review(review_id: int) -> Any:
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db()
    review = conn.execute('SELECT * FROM reviews WHERE id = ?', (review_id,)).fetchone()
    
    if review and review['user_id'] == session['user_id']:
        conn.execute('DELETE FROM reviews WHERE id = ?', (review_id,))
        conn.commit()
        flash('Review deleted successfully')
        show_id = review['show_id']
    else:
        flash('Cannot delete this review')
        show_id = 1
    
    conn.close()
    return redirect(url_for('show_detail', show_id=show_id))


@app.route('/edit_review/<int:review_id>', methods=['GET', 'POST'])
def edit_review(review_id: int) -> Any:
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db()
    review = conn.execute('SELECT * FROM reviews WHERE id = ?', (review_id,)).fetchone()
    
    if not review or review['user_id'] != session['user_id']:
        conn.close()
        flash('Cannot edit this review')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        rating = int(request.form['rating'])
        comment = request.form.get('comment', '')
        
        conn.execute('UPDATE reviews SET rating = ?, comment = ? WHERE id = ?',
                    (rating, comment, review_id))
        conn.commit()
        conn.close()
        flash('Review updated successfully')
        return redirect(url_for('show_detail', show_id=review['show_id']))
    
    conn.close()
    return render_template('edit_review.html', review=review)


@app.errorhandler(404)
def not_found(error: Any) -> tuple[str, int]:
    return '<h1>404 - Page Not Found</h1><a href="/">Go Home</a>', 404


@app.errorhandler(500)
def server_error(error: Any) -> tuple[str, int]:
    return '<h1>500 - Server Error</h1><a href="/">Go Home</a>', 500


if __name__ == '__main__':
    init_db()
    
    conn = get_db()
    show_count = conn.execute('SELECT COUNT(*) FROM shows').fetchone()[0]
    
    if show_count == 0:
        shows = [
            ('Breaking Bad', 'Chemistry teacher turns meth kingpin', 'Crime, Drama', 2008),
            ('Game of Thrones', 'Noble families fight for the Iron Throne', 'Fantasy, Drama', 2011),
            ('Stranger Things', 'Kids vs supernatural forces in the 80s', 'Sci-Fi, Horror', 2016),
        ]
        conn.executemany('INSERT INTO shows (title, description, genre, release_year) VALUES (?, ?, ?, ?)', shows)
        conn.commit()
    
    conn.close()
    app.run(debug=True)
