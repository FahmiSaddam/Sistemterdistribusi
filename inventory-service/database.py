"""
Database initialization and utilities for Inventory Service
"""
import sqlite3
import logging
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class Database:
    """Database manager for Inventory Service"""
    
    def __init__(self, db_path):
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        """Initialize database with schema"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Create products table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT,
                    price REAL NOT NULL,
                    stock INTEGER NOT NULL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create index on product name
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_product_name 
                ON products(name)
            """)
            
            conn.commit()
            logger.info("Database initialized successfully")
            
            # Insert sample data if table is empty
            cursor.execute("SELECT COUNT(*) FROM products")
            if cursor.fetchone()[0] == 0:
                self._insert_sample_data(conn)
    
    def _insert_sample_data(self, conn):
        """Insert sample products for testing"""
        sample_products = [
            ("Laptop", "High-performance laptop", 15000000, 10),
            ("Mouse", "Wireless mouse", 250000, 50),
            ("Keyboard", "Mechanical keyboard", 750000, 30),
            ("Monitor", "27-inch 4K monitor", 5000000, 15),
            ("Headset", "Gaming headset", 1200000, 25),
        ]
        
        cursor = conn.cursor()
        cursor.executemany("""
            INSERT INTO products (name, description, price, stock)
            VALUES (?, ?, ?, ?)
        """, sample_products)
        conn.commit()
        logger.info(f"Inserted {len(sample_products)} sample products")
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        try:
            yield conn
        finally:
            conn.close()
