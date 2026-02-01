import pytest
from app import app
from database import init_db, get_db, hash_password
import os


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
