import sqlite3
from functools import lru_cache
from contextlib import contextmanager

class Database:
    def __init__(self, db_path):
        self.db_path = db_path
        self.connection = sqlite3.connect(db_path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        
    @contextmanager
    def get_cursor(self):
        cursor = self.connection.cursor()
        try:
            yield cursor
            self.connection.commit()
        except Exception as e:
            self.connection.rollback()
            raise e
        finally:
            cursor.close()

db = Database('db/db.sqlite3')

def get_articles():
    with db.get_cursor() as cursor:
        cursor.execute('SELECT article FROM images')
        articles = [row['article'] for row in cursor.fetchall()]
        return articles

@lru_cache(maxsize=100)
def get_image_for_article(article):
    with db.get_cursor() as cursor:
        cursor.execute('SELECT image_data FROM images WHERE article = ?', (article,))
        row = cursor.fetchone()
        return row['image_data'] if row else None

@lru_cache(maxsize=100)
def get_image_and_name(article):
    with db.get_cursor() as cursor:
        cursor.execute('SELECT image_data, name FROM images WHERE article = ?', (article,))
        row = cursor.fetchone()
        return row['image_data'], row['name'] if row else (None, None)
