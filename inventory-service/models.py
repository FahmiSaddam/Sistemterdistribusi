"""
Data models and business logic for Inventory Service
"""
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class Product:
    """Product model representing an item in inventory"""
    
    def __init__(self, id=None, name=None, description=None, price=None, 
                 stock=None, created_at=None, updated_at=None):
        self.id = id
        self.name = name
        self.description = description
        self.price = price
        self.stock = stock
        self.created_at = created_at
        self.updated_at = updated_at
    
    @staticmethod
    def from_db_row(row):
        """Create Product instance from database row"""
        return Product(
            id=row['id'],
            name=row['name'],
            description=row['description'],
            price=row['price'],
            stock=row['stock'],
            created_at=row['created_at'],
            updated_at=row['updated_at']
        )
    
    def to_dict(self):
        """Convert Product to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'price': self.price,
            'stock': self.stock,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }


class ProductRepository:
    """Repository for product data operations"""
    
    def __init__(self, database):
        self.db = database
    
    def get_all_products(self):
        """Get all products from database"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM products ORDER BY id")
            rows = cursor.fetchall()
            return [Product.from_db_row(row) for row in rows]
    
    def get_product_by_id(self, product_id):
        """Get a product by ID"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
            row = cursor.fetchone()
            return Product.from_db_row(row) if row else None
    
    def create_product(self, name, description, price, stock):
        """Create a new product"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO products (name, description, price, stock)
                VALUES (?, ?, ?, ?)
            """, (name, description, price, stock))
            conn.commit()
            product_id = cursor.lastrowid
            logger.info(f"Created product: {name} (ID: {product_id})")
            return self.get_product_by_id(product_id)
    
    def update_stock(self, product_id, new_stock):
        """Update product stock"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE products 
                SET stock = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_stock, product_id))
            conn.commit()
            logger.info(f"Updated stock for product {product_id}: {new_stock}")
    
    def reserve_stock(self, product_id, quantity):
        """
        Reserve stock for an order (atomic operation)
        Returns True if successful, False if insufficient stock
        """
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get current stock with row lock
            cursor.execute("""
                SELECT stock FROM products WHERE id = ?
            """, (product_id,))
            row = cursor.fetchone()
            
            if not row:
                logger.warning(f"Product {product_id} not found")
                return False
            
            current_stock = row['stock']
            
            # Check if sufficient stock
            if current_stock < quantity:
                logger.warning(
                    f"Insufficient stock for product {product_id}: "
                    f"requested {quantity}, available {current_stock}"
                )
                return False
            
            # Decrease stock
            new_stock = current_stock - quantity
            cursor.execute("""
                UPDATE products 
                SET stock = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_stock, product_id))
            conn.commit()
            
            logger.info(
                f"Reserved {quantity} units of product {product_id}. "
                f"Stock: {current_stock} -> {new_stock}"
            )
            return True
    
    def release_stock(self, product_id, quantity):
        """
        Release reserved stock (e.g., when order is cancelled)
        """
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get current stock
            cursor.execute("""
                SELECT stock FROM products WHERE id = ?
            """, (product_id,))
            row = cursor.fetchone()
            
            if not row:
                logger.warning(f"Product {product_id} not found")
                return False
            
            current_stock = row['stock']
            new_stock = current_stock + quantity
            
            # Increase stock
            cursor.execute("""
                UPDATE products 
                SET stock = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_stock, product_id))
            conn.commit()
            
            logger.info(
                f"Released {quantity} units of product {product_id}. "
                f"Stock: {current_stock} -> {new_stock}"
            )
            return True
