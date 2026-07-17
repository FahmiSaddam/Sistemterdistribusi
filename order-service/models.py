"""
Data models and business logic for Order Service
"""
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class OrderStatus:
    """Order status constants"""
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    FAILED = "FAILED"


class Order:
    """Order model representing a customer order"""
    
    def __init__(self, id=None, product_id=None, product_name=None, 
                 quantity=None, price_per_unit=None, total_price=None,
                 status=OrderStatus.PENDING, customer_name=None,
                 created_at=None, updated_at=None):
        self.id = id
        self.product_id = product_id
        self.product_name = product_name
        self.quantity = quantity
        self.price_per_unit = price_per_unit
        self.total_price = total_price
        self.status = status
        self.customer_name = customer_name
        self.created_at = created_at
        self.updated_at = updated_at
    
    @staticmethod
    def from_db_row(row):
        """Create Order instance from database row"""
        return Order(
            id=row['id'],
            product_id=row['product_id'],
            product_name=row['product_name'],
            quantity=row['quantity'],
            price_per_unit=row['price_per_unit'],
            total_price=row['total_price'],
            status=row['status'],
            customer_name=row['customer_name'],
            created_at=row['created_at'],
            updated_at=row['updated_at']
        )
    
    def to_dict(self):
        """Convert Order to dictionary"""
        return {
            'id': self.id,
            'product_id': self.product_id,
            'product_name': self.product_name,
            'quantity': self.quantity,
            'price_per_unit': self.price_per_unit,
            'total_price': self.total_price,
            'status': self.status,
            'customer_name': self.customer_name,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }


class OrderRepository:
    """Repository for order data operations"""
    
    def __init__(self, database):
        self.db = database
    
    def get_all_orders(self):
        """Get all orders from database"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM orders ORDER BY created_at DESC")
            rows = cursor.fetchall()
            return [Order.from_db_row(row) for row in rows]
    
    def get_order_by_id(self, order_id):
        """Get an order by ID"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
            row = cursor.fetchone()
            return Order.from_db_row(row) if row else None
    
    def create_order(self, product_id, product_name, quantity, 
                    price_per_unit, customer_name=None):
        """Create a new order with PENDING status"""
        total_price = quantity * price_per_unit
        
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO orders 
                (product_id, product_name, quantity, price_per_unit, 
                 total_price, status, customer_name)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (product_id, product_name, quantity, price_per_unit, 
                  total_price, OrderStatus.PENDING, customer_name))
            conn.commit()
            order_id = cursor.lastrowid
            
            logger.info(
                f"Created order {order_id}: {quantity}x {product_name} "
                f"for customer {customer_name or 'Anonymous'}"
            )
            
            return self.get_order_by_id(order_id)
    
    def update_order_status(self, order_id, status):
        """Update order status"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE orders 
                SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (status, order_id))
            conn.commit()
            
            logger.info(f"Updated order {order_id} status to {status}")
    
    def delete_order(self, order_id):
        """Delete an order"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM orders WHERE id = ?", (order_id,))
            conn.commit()
            
            logger.info(f"Deleted order {order_id}")
            return cursor.rowcount > 0
    
    def get_orders_by_status(self, status):
        """Get orders filtered by status"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM orders WHERE status = ? ORDER BY created_at DESC", 
                (status,)
            )
            rows = cursor.fetchall()
            return [Order.from_db_row(row) for row in rows]
