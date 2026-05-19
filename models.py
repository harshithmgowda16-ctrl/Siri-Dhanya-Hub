import sqlite3
import os
from datetime import datetime

def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            place TEXT NOT NULL,
            profile_pic TEXT,
            user_type TEXT NOT NULL CHECK(user_type IN ('seller', 'buyer')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Products table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            quantity INTEGER NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            image TEXT,
            seller_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (seller_id) REFERENCES users (id)
        )
    ''')
    
    # Orders table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            buyer_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            total_price REAL NOT NULL,
            payment_status TEXT DEFAULT 'pending',
            order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products (id),
            FOREIGN KEY (buyer_id) REFERENCES users (id)
        )
    ''')
    
    conn.commit()
    conn.close()

def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

class User:
    @staticmethod
    def create_user(name, phone, email, password, place, profile_pic, user_type):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute('''
                INSERT INTO users (name, phone, email, password, place, profile_pic, user_type)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (name, phone, email, password, place, profile_pic, user_type))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()
    
    @staticmethod
    def get_user_by_email(email):
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        conn.close()
        return user
    
    @staticmethod
    def get_user_by_id(user_id):
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
        conn.close()
        return user

class Product:
    @staticmethod
    def add_product(name, description, quantity, category, price, image, seller_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO products (name, description, quantity, category, price, image, seller_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (name, description, quantity, category, price, image, seller_id))
        conn.commit()
        product_id = cursor.lastrowid
        conn.close()
        return product_id
    
    @staticmethod
    def get_products():
        conn = get_db_connection()
        products = conn.execute('''
            SELECT p.*, u.name as seller_name 
            FROM products p 
            JOIN users u ON p.seller_id = u.id 
            WHERE p.quantity > 0
            ORDER BY p.created_at DESC
        ''').fetchall()
        conn.close()
        return products
    
    @staticmethod
    def get_products_by_seller(seller_id):
        conn = get_db_connection()
        products = conn.execute('''
            SELECT * FROM products 
            WHERE seller_id = ? 
            ORDER BY created_at DESC
        ''', (seller_id,)).fetchall()
        conn.close()
        return products
    
    @staticmethod
    def get_product_by_id(product_id):
        conn = get_db_connection()
        product = conn.execute('''
            SELECT p.*, u.name as seller_name, u.place as seller_place
            FROM products p 
            JOIN users u ON p.seller_id = u.id 
            WHERE p.id = ?
        ''', (product_id,)).fetchone()
        conn.close()
        return product
    
    @staticmethod
    def update_product(product_id, name, description, quantity, category, price, image=None):
        conn = get_db_connection()
        if image:
            conn.execute('''
                UPDATE products 
                SET name=?, description=?, quantity=?, category=?, price=?, image=?
                WHERE id=?
            ''', (name, description, quantity, category, price, image, product_id))
        else:
            conn.execute('''
                UPDATE products 
                SET name=?, description=?, quantity=?, category=?, price=?
                WHERE id=?
            ''', (name, description, quantity, category, price, product_id))
        conn.commit()
        conn.close()
    
    @staticmethod
    def delete_product(product_id):
        conn = get_db_connection()
        conn.execute('DELETE FROM products WHERE id = ?', (product_id,))
        conn.commit()
        conn.close()

class Order:
    @staticmethod
    def create_order(product_id, buyer_id, quantity, total_price):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO orders (product_id, buyer_id, quantity, total_price)
            VALUES (?, ?, ?, ?)
        ''', (product_id, buyer_id, quantity, total_price))
        
        # Update product quantity
        cursor.execute('''
            UPDATE products 
            SET quantity = quantity - ? 
            WHERE id = ? AND quantity >= ?
        ''', (quantity, product_id, quantity))
        
        conn.commit()
        order_id = cursor.lastrowid
        conn.close()
        return order_id
    
    @staticmethod
    def get_seller_stats(seller_id):
        conn = get_db_connection()
        stats = conn.execute('''
            SELECT 
                COUNT(DISTINCT p.id) as total_products,
                COUNT(o.id) as total_sales,
                COALESCE(SUM(o.total_price), 0) as total_revenue
            FROM products p
            LEFT JOIN orders o ON p.id = o.product_id
            WHERE p.seller_id = ?
        ''', (seller_id,)).fetchone()
        conn.close()
        return stats

# Initialize database when this module is imported
init_db()