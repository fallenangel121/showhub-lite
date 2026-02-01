import sqlite3
from typing import Any

from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import get_db, init_db, hash_password, verify_password

app = Flask(__name__)
app.secret_key = 'dev-secret-key-change-in-production'


@app.route('/')
def index() -> str:
    conn = get_db()
    shows = conn.execute('''
        SELECT shows.*,
               AVG(reviews.rating) as avg_rating,
               COUNT(reviews.id) as review_count
        FROM shows
        LEFT JOIN reviews ON shows.id = reviews.show_id
        GROUP BY shows.id
        ORDER BY shows.title
    ''').fetchall()
    conn.close()
    return render_template('index.html', shows=shows)


@app.route('/search')
def search() -> str:
    query = request.args.get('q', '').strip()
    conn = get_db()

    if query:
        shows = conn.execute(
            'SELECT * FROM shows WHERE LOWER(title) LIKE LOWER(?) OR LOWER(genre) LIKE LOWER(?) ORDER BY title',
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
        ORDER BY reviews.id DESC
    ''', (show_id,)).fetchall()

    # Calculate average rating
    avg_rating = conn.execute(
        'SELECT AVG(rating) as avg FROM reviews WHERE show_id = ?',
        (show_id,)
    ).fetchone()['avg']

    review_count = len(reviews)
    conn.close()
    return render_template('show_detail.html', show=show, reviews=reviews,
                          avg_rating=avg_rating or 0, review_count=review_count)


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
def profile(username: str) -> Any:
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
    return render_template('404.html'), 404


@app.errorhandler(500)
def server_error(error: Any) -> tuple[str, int]:
    return render_template('500.html'), 500


if __name__ == '__main__':
    init_db()

    conn = get_db()
    show_count = conn.execute('SELECT COUNT(*) FROM shows').fetchone()[0]

    if show_count == 0:
        shows = [
            ('Breaking Bad', 'Chemistry teacher turns meth kingpin', 'Crime, Drama', 2008),
            ('Game of Thrones', 'Noble families fight for the Iron Throne', 'Fantasy, Drama', 2011),
            ('Stranger Things', 'Kids vs supernatural forces in the 80s', 'Sci-Fi, Horror', 2016),
            ('The Wire', 'Baltimore drug scene through the eyes of cops and dealers', 'Crime, Drama', 2002),
            ('The Sopranos', 'Mob boss balances family life and crime business', 'Crime, Drama', 1999),
            ('True Detective', 'Dark anthology crime series with complex characters', 'Crime, Mystery', 2014),
            ('Westworld', 'AI hosts gain consciousness in futuristic theme park', 'Sci-Fi, Western', 2016),
            ('Black Mirror', 'Dystopian tales examining modern society and technology', 'Sci-Fi, Thriller', 2011),
            ('The Expanse', 'Humanity colonizes the solar system, political intrigue ensues', 'Sci-Fi, Drama', 2015),
            ('Dark', 'German sci-fi thriller about time travel and family secrets', 'Sci-Fi, Mystery', 2017),
            ('The Witcher', 'Monster hunter navigates a world of magic and destiny', 'Fantasy, Adventure', 2019),
            ('Chernobyl', 'Dramatization of the 1986 nuclear disaster', 'Drama, History', 2019),
            ('Peaky Blinders', 'British gang rises to power in post-WWI Birmingham', 'Crime, Drama', 2013),
            ('Better Call Saul', 'Transformation of lawyer Jimmy McGill into Saul Goodman', 'Crime, Drama', 2015),
            ('Succession', 'Media dynasty family fights for control of empire', 'Drama', 2018),
            ('The Last of Us', 'Post-apocalyptic journey through fungal pandemic', 'Drama, Horror', 2023),
            ('House of the Dragon', 'Targaryen civil war for the Iron Throne', 'Fantasy, Drama', 2022),
            ('Wednesday', 'Wednesday Addams solves mysteries at Nevermore Academy', 'Comedy, Horror', 2022),
            ('The Crown', 'Reign of Queen Elizabeth II and British royal family', 'Drama, History', 2016),
            ('Narcos', 'Rise and fall of Colombian drug cartels', 'Crime, Drama', 2015),
            ('Mindhunter', 'FBI agents pioneer criminal profiling in the 70s', 'Crime, Thriller', 2017),
            ('Fargo', 'Anthology of crime stories in the Midwest', 'Crime, Drama', 2014),
            ('Twin Peaks', 'FBI agent investigates murder in mysterious town', 'Mystery, Drama', 1990),
            ('Mr. Robot', 'Hacker fights against corporate corruption', 'Drama, Thriller', 2015),
            ('The Boys', 'Dark take on superheroes and corporate corruption', 'Action, Comedy', 2019),
            ('Attack on Titan', 'Humanity fights giant humanoid creatures', 'Anime, Action', 2013),
            ('Arcane', 'Two sisters divided by conflict in steampunk city', 'Animation, Action', 2021),
            ('The Mandalorian', 'Bounty hunter protects child in Star Wars', 'Sci-Fi, Adventure', 2019),
            ('Sherlock', 'Modern adaptation of Sherlock Holmes mysteries', 'Crime, Mystery', 2010),
            ('Dexter', 'Forensic expert moonlights as vigilante serial killer', 'Crime, Thriller', 2006),
            ('Ozark', 'Financial advisor launders money for Mexican cartel', 'Crime, Drama', 2017),
        ]
        conn.executemany('INSERT INTO shows (title, description, genre, release_year) VALUES (?, ?, ?, ?)', shows)

        # Add 20 sample users
        users = [
            ('john_smith', 'john@example.com', hash_password('password123')),
            ('emma_wilson', 'emma@example.com', hash_password('password123')),
            ('mike_jones', 'mike@example.com', hash_password('password123')),
            ('sarah_brown', 'sarah@example.com', hash_password('password123')),
            ('david_davis', 'david@example.com', hash_password('password123')),
            ('lisa_garcia', 'lisa@example.com', hash_password('password123')),
            ('tom_martinez', 'tom@example.com', hash_password('password123')),
            ('anna_rodriguez', 'anna@example.com', hash_password('password123')),
            ('chris_lopez', 'chris@example.com', hash_password('password123')),
            ('emily_lee', 'emily@example.com', hash_password('password123')),
            ('james_white', 'james@example.com', hash_password('password123')),
            ('sophia_harris', 'sophia@example.com', hash_password('password123')),
            ('daniel_clark', 'daniel@example.com', hash_password('password123')),
            ('olivia_walker', 'olivia@example.com', hash_password('password123')),
            ('ryan_hall', 'ryan@example.com', hash_password('password123')),
            ('mia_allen', 'mia@example.com', hash_password('password123')),
            ('kevin_young', 'kevin@example.com', hash_password('password123')),
            ('grace_king', 'grace@example.com', hash_password('password123')),
            ('alex_wright', 'alex@example.com', hash_password('password123')),
            ('natalie_scott', 'natalie@example.com', hash_password('password123')),
        ]
        conn.executemany('INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)', users)

        # Add sample reviews from random users
        import random
        reviews = []
        for show_id in range(1, 31):  # 30 shows
            num_reviews = random.randint(2, 8)  # Each show gets 2-8 reviews
            for _ in range(num_reviews):
                user_id = random.randint(1, 20)  # Random user
                rating = random.randint(3, 5)  # Rating between 3-5
                comments = [
                    'Amazing show! Highly recommend it.',
                    'One of the best series I have ever watched.',
                    'Great storytelling and excellent characters.',
                    'Absolutely loved every episode!',
                    'Must watch! Cannot wait for the next season.',
                    'Brilliant writing and acting.',
                    'This show exceeded all my expectations.',
                    'A masterpiece of television.',
                    'Kept me on the edge of my seat.',
                    'The character development is outstanding.',
                ]
                comment = random.choice(comments)
                reviews.append((user_id, show_id, rating, comment))

        conn.executemany('INSERT INTO reviews (user_id, show_id, rating, comment) VALUES (?, ?, ?, ?)', reviews)
        conn.commit()

    conn.close()
    app.run(debug=True)
