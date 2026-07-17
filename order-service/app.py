"""
Order Service - Flask REST API
Manages customer orders and communicates with Inventory Service
"""
import sys
import os
import logging
from flask import Flask, jsonify, request

# Add parent directory to path to import shared config
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared.config import ORDER_SERVICE_PORT, ORDER_DB_PATH, LOG_LEVEL, LOG_FORMAT

from database import Database
from models import OrderRepository, OrderStatus
from inventory_client import InventoryClient, InventoryServiceError

# Configure logging
logging.basicConfig(level=LOG_LEVEL, format=LOG_FORMAT)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Initialize database and repository
db = Database(ORDER_DB_PATH)
order_repo = OrderRepository(db)

# Initialize Inventory Service client
inventory_client = InventoryClient()


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    # Check if Inventory Service is reachable
    inventory_healthy = inventory_client.health_check()
    
    return jsonify({
        'status': 'healthy',
        'service': 'order-service',
        'inventory_service': 'reachable' if inventory_healthy else 'unreachable'
    }), 200


@app.route('/orders', methods=['GET'])
def get_orders():
    """Get all orders"""
    try:
        # Optional status filter
        status = request.args.get('status')
        
        if status:
            orders = order_repo.get_orders_by_status(status)
        else:
            orders = order_repo.get_all_orders()
        
        return jsonify({
            'orders': [o.to_dict() for o in orders],
            'count': len(orders)
        }), 200
    except Exception as e:
        logger.error(f"Error getting orders: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/orders/<int:order_id>', methods=['GET'])
def get_order(order_id):
    """Get a specific order by ID"""
    try:
        order = order_repo.get_order_by_id(order_id)
        if order:
            return jsonify(order.to_dict()), 200
        else:
            return jsonify({'error': 'Order not found'}), 404
    except Exception as e:
        logger.error(f"Error getting order {order_id}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/orders', methods=['POST'])
def create_order():
    """
    Create a new order
    Two-phase process:
    1. Create order with PENDING status
    2. Reserve stock from Inventory Service
    3. Update order status to CONFIRMED or FAILED
    """
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['product_id', 'quantity']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        product_id = data['product_id']
        quantity = data['quantity']
        customer_name = data.get('customer_name', 'Anonymous')
        
        # Validate data types
        if not isinstance(product_id, int) or product_id <= 0:
            return jsonify({'error': 'Product ID must be a positive integer'}), 400
        
        if not isinstance(quantity, int) or quantity <= 0:
            return jsonify({'error': 'Quantity must be a positive integer'}), 400
        
        # Step 1: Get product details from Inventory Service
        try:
            product_data = inventory_client.get_product(product_id)
        except InventoryServiceError as e:
            logger.error(f"Failed to get product {product_id}: {str(e)}")
            return jsonify({
                'error': 'Product not found or Inventory Service unavailable',
                'details': str(e)
            }), 404
        
        # Step 2: Create order with PENDING status
        order = order_repo.create_order(
            product_id=product_id,
            product_name=product_data['name'],
            quantity=quantity,
            price_per_unit=product_data['price'],
            customer_name=customer_name
        )
        
        # Step 3: Try to reserve stock
        try:
            reserve_result = inventory_client.reserve_stock(product_id, quantity)
            
            # Stock reserved successfully
            order_repo.update_order_status(order.id, OrderStatus.CONFIRMED)
            order = order_repo.get_order_by_id(order.id)
            
            logger.info(f"Order {order.id} confirmed successfully")
            
            return jsonify({
                'message': 'Order created successfully',
                'order': order.to_dict()
            }), 201
            
        except InventoryServiceError as e:
            # Failed to reserve stock
            order_repo.update_order_status(order.id, OrderStatus.FAILED)
            order = order_repo.get_order_by_id(order.id)
            
            logger.warning(f"Order {order.id} failed: {str(e)}")
            
            return jsonify({
                'error': 'Failed to create order',
                'reason': str(e),
                'order': order.to_dict()
            }), 400
        
    except Exception as e:
        logger.error(f"Error creating order: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/orders/<int:order_id>', methods=['DELETE'])
def cancel_order(order_id):
    """
    Cancel an order
    If order is CONFIRMED, release the reserved stock
    """
    try:
        # Get order details
        order = order_repo.get_order_by_id(order_id)
        if not order:
            return jsonify({'error': 'Order not found'}), 404
        
        # If order is CONFIRMED, need to release stock
        if order.status == OrderStatus.CONFIRMED:
            try:
                inventory_client.release_stock(order.product_id, order.quantity)
                logger.info(
                    f"Released {order.quantity} units of product {order.product_id} "
                    f"for cancelled order {order_id}"
                )
            except InventoryServiceError as e:
                logger.error(f"Failed to release stock for order {order_id}: {str(e)}")
                return jsonify({
                    'error': 'Failed to release stock',
                    'details': str(e)
                }), 500
        
        # Delete order
        order_repo.delete_order(order_id)
        
        return jsonify({
            'message': 'Order cancelled successfully',
            'order_id': order_id,
            'stock_released': order.status == OrderStatus.CONFIRMED
        }), 200
        
    except Exception as e:
        logger.error(f"Error cancelling order {order_id}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    logger.error(f"Internal error: {str(error)}")
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    logger.info(f"Starting Order Service on port {ORDER_SERVICE_PORT}")
    logger.info("Checking connection to Inventory Service...")
    
    if inventory_client.health_check():
        logger.info("✓ Successfully connected to Inventory Service")
    else:
        logger.warning("✗ Cannot connect to Inventory Service - please ensure it is running")
    
    app.run(host='0.0.0.0', port=ORDER_SERVICE_PORT, debug=True)
