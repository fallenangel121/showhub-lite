import pytest
from app import app
from database import init_db, get_db, hash_password
import os

@app.route('/trigger-500-error')
def trigger_500_error():
    raise Exception('Intentional 500 error for testing')


@pytest.fixture
def client():
    app.config['TESTING'] = True
    if os.path.exists('showhub.db'):
        os.remove('showhub.db')

    init_db()

    conn = get_db()
    conn.execute('INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)',
                ('testuser', 'test@example.com', hash_password('password123')))
    conn.execute('INSERT INTO shows (title, description, genre, release_year) VALUES (?, ?, ?, ?)',
                ('Test Show', 'A test show', 'Drama', 2020))
    conn.commit()
    conn.close()

    with app.test_client() as client:
        yield client


def test_index(client):
    response = client.get('/')
    assert response.status_code == 200
    assert b'Test Show' in response.data


def test_show_detail(client):
    response = client.get('/show/1')
    assert response.status_code == 200
    assert b'Test Show' in response.data


def test_register(client):
    response = client.post('/register', data={
        'username': 'newuser',
        'email': 'new@example.com',
        'password': 'password123'
    }, follow_redirects=True)
    assert response.status_code == 200


def test_login(client):
    response = client.post('/login', data={
        'email': 'test@example.com',
        'password': 'password123'
    }, follow_redirects=True)
    assert response.status_code == 200


def test_add_review(client):
    client.post('/login', data={
        'email': 'test@example.com',
        'password': 'password123'
    })

    response = client.post('/add_review/1', data={
        'rating': 5,
        'comment': 'Great show!'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'Great show!' in response.data


def test_search(client):
    response = client.get('/search?q=Test')
    assert response.status_code == 200
    assert b'Test Show' in response.data


def test_search_case_insensitive(client):
    response = client.get('/search?q=test')
    assert response.status_code == 200
    assert b'Test Show' in response.data


def test_logout(client):
    client.post('/login', data={
        'email': 'test@example.com',
        'password': 'password123'
    })

    response = client.get('/logout', follow_redirects=True)
    assert response.status_code == 200


def test_profile(client):
    response = client.get('/profile/testuser')
    assert response.status_code == 200
    assert b'testuser' in response.data


def test_edit_review(client):
    client.post('/login', data={
        'email': 'test@example.com',
        'password': 'password123'
    })

    client.post('/add_review/1', data={
        'rating': 5,
        'comment': 'Great show!'
    })

    response = client.post('/edit_review/1', data={
        'rating': 4,
        'comment': 'Pretty good!'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'Pretty good!' in response.data


def test_delete_review(client):
    client.post('/login', data={
        'email': 'test@example.com',
        'password': 'password123'
    })

    client.post('/add_review/1', data={
        'rating': 5,
        'comment': 'Great show!'
    })

    response = client.post('/delete_review/1', follow_redirects=True)
    assert response.status_code == 200


def test_login_invalid_credentials(client):
    response = client.post('/login', data={
        'email': 'test@example.com',
        'password': 'wrongpassword'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Invalid credentials' in response.data


def test_register_duplicate_user(client):
    response = client.post('/register', data={
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'password123'
    }, follow_redirects=True)
    assert response.status_code == 200


def test_search_empty_query(client):
    response = client.get('/search?q=')
    assert response.status_code == 200


def test_add_review_duplicate(client):
    client.post('/login', data={
        'email': 'test@example.com',
        'password': 'password123'
    })

    client.post('/add_review/1', data={
        'rating': 5,
        'comment': 'Great show!'
    })

    response = client.post('/add_review/1', data={
        'rating': 4,
        'comment': 'Another review'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'already reviewed' in response.data


def test_add_review_not_logged_in(client):
    response = client.post('/add_review/1', data={
        'rating': 5,
        'comment': 'Test'
    }, follow_redirects=True)
    assert response.status_code == 200


def test_edit_review_not_logged_in(client):
    response = client.get('/edit_review/1', follow_redirects=True)
    assert response.status_code == 200


def test_edit_review_get(client):
    client.post('/login', data={
        'email': 'test@example.com',
        'password': 'password123'
    })

    client.post('/add_review/1', data={
        'rating': 5,
        'comment': 'Great!'
    })

    response = client.get('/edit_review/1')
    assert response.status_code == 200


def test_edit_review_unauthorized(client):
    conn = get_db()
    conn.execute('INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)',
                ('otheruser', 'other@example.com', hash_password('password123')))
    conn.commit()

    client.post('/login', data={
        'email': 'test@example.com',
        'password': 'password123'
    })

    client.post('/add_review/1', data={
        'rating': 5,
        'comment': 'Great!'
    })

    client.get('/logout')

    client.post('/login', data={
        'email': 'other@example.com',
        'password': 'password123'
    })

    response = client.get('/edit_review/1', follow_redirects=True)
    assert response.status_code == 200
    assert b'Cannot edit this review' in response.data


def test_delete_review_not_logged_in(client):
    response = client.post('/delete_review/1', follow_redirects=True)
    assert response.status_code == 200


def test_delete_review_unauthorized(client):
    conn = get_db()
    conn.execute('INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)',
                ('otheruser2', 'other2@example.com', hash_password('password123')))
    conn.commit()

    client.post('/login', data={
        'email': 'test@example.com',
        'password': 'password123'
    })

    client.post('/add_review/1', data={
        'rating': 5,
        'comment': 'Great!'
    })

    client.get('/logout')

    client.post('/login', data={
        'email': 'other2@example.com',
        'password': 'password123'
    })

    response = client.post('/delete_review/1', follow_redirects=True)
    assert response.status_code == 200
    assert b'Cannot delete this review' in response.data


def test_profile_nonexistent_user(client):
    response = client.get('/profile/nonexistent', follow_redirects=True)
    assert response.status_code == 200


def test_register_get(client):
    response = client.get('/register')
    assert response.status_code == 200


def test_login_get(client):
    response = client.get('/login')
    assert response.status_code == 200


def test_404_error(client):
    response = client.get('/nonexistent')
    assert response.status_code == 404


def test_500_error(client):
    app.config['TESTING'] = False
    response = client.get('/trigger-500-error')
    app.config['TESTING'] = True
    assert response.status_code == 500
