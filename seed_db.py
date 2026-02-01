from database import get_db, init_db, hash_password
import random

init_db()
conn = get_db()

# Add shows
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
    ('The Mandalorian', 'Bounty hunter protects mysterious child in Star Wars universe', 'Sci-Fi, Adventure', 2019),
    ('Sherlock', 'Modern adaptation of Sherlock Holmes mysteries', 'Crime, Mystery', 2010),
    ('Dexter', 'Forensic expert moonlights as vigilante serial killer', 'Crime, Thriller', 2006),
    ('Ozark', 'Financial advisor launders money for Mexican cartel', 'Crime, Drama', 2017),
]
conn.executemany('INSERT INTO shows (title, description, genre, release_year) VALUES (?, ?, ?, ?)', shows)
print(f'Added {len(shows)} shows')

# Add users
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
print(f'Added {len(users)} users')

# Add reviews
reviews = []
used_combinations = set()
for show_id in range(1, 32):
    num_reviews = random.randint(2, 8)
    for _ in range(num_reviews):
        # Make sure user hasn't reviewed this show yet
        attempts = 0
        while attempts < 50:
            user_id = random.randint(1, 20)
            if (user_id, show_id) not in used_combinations:
                used_combinations.add((user_id, show_id))
                break
            attempts += 1
        
        if attempts >= 50:
            break  # Skip if we can't find unique combination
        
        rating = random.randint(3, 5)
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
print(f'Added {len(reviews)} reviews')

conn.commit()
conn.close()
print('Database seeded successfully!')
