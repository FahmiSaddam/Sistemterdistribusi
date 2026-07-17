"""
Inventory Service - Flask REST API
Manages product inventory and stock operations
"""
import sys
import os
import logging
from flask import Flask, jsonify, request

# Add parent directory to path to import shared config
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared.config import INVENTORY_SERVICE_PORT, INVENTORY_DB_PATH, LOG_LEVEL, LOG_FORMAT

from database import Database
from models import ProductRepository

# Configure logging
logging.basicConfig(level=LOG_LEVEL, format=LOG_FORMAT)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Initialize database and repository
db = Database(INVENTORY_DB_PATH)
product_repo = ProductRepository(db)


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'inventory-service'
    }), 200


@app.route('/products', methods=['GET'])
def get_products():
    """Get all products"""
    try:
        products = product_repo.get_all_products()
        return jsonify({
            'products': [p.to_dict() for p in products],
            'count': len(products)
        }), 200
    except Exception as e:
        logger.error(f"Error getting products: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/products/<int:product_id>', methods=['GET'])
def get_product(product_id):
    """Get a specific product by ID"""
    try:
        product = product_repo.get_product_by_id(product_id)
        if product:
            return jsonify(product.to_dict()), 200
        else:
            return jsonify({'error': 'Product not found'}), 404
    except Exception as e:
        logger.error(f"Error getting product {product_id}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/products', methods=['POST'])
def create_product():
    """Create a new product"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['name', 'price', 'stock']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Validate data types
        if not isinstance(data['price'], (int, float)) or data['price'] < 0:
            return jsonify({'error': 'Price must be a positive number'}), 400
        
        if not isinstance(data['stock'], int) or data['stock'] < 0:
            return jsonify({'error': 'Stock must be a positive integer'}), 400
        
        # Create product
        product = product_repo.create_product(
            name=data['name'],
            description=data.get('description', ''),
            price=data['price'],
            stock=data['stock']
        )
        
        logger.info(f"Created product: {product.name} (ID: {product.id})")
        return jsonify(product.to_dict()), 201
        
    except Exception as e:
        logger.error(f"Error creating product: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/products/<int:product_id>/reserve', methods=['POST'])
def reserve_stock(product_id):
    """Reserve stock for an order"""
    try:
        data = request.get_json()
        
        # Validate quantity
        if 'quantity' not in data:
            return jsonify({'error': 'Missing required field: quantity'}), 400
        
        quantity = data['quantity']
        if not isinstance(quantity, int) or quantity <= 0:
            return jsonify({'error': 'Quantity must be a positive integer'}), 400
        
        # Check if product exists
        product = product_repo.get_product_by_id(product_id)
        if not product:
            return jsonify({'error': 'Product not found'}), 404
        
        # Try to reserve stock
        success = product_repo.reserve_stock(product_id, quantity)
        
        if success:
            updated_product = product_repo.get_product_by_id(product_id)
            return jsonify({
                'message': 'Stock reserved successfully',
                'reserved': True,
                'product': updated_product.to_dict()
            }), 200
        else:
            return jsonify({
                'error': 'Insufficient stock',
                'reserved': False,
                'available_stock': product.stock,
                'requested': quantity
            }), 400
            
    except Exception as e:
        logger.error(f"Error reserving stock for product {product_id}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/products/<int:product_id>/release', methods=['POST'])
def release_stock(product_id):
    """Release reserved stock (e.g., when order is cancelled)"""
    try:
        data = request.get_json()
        
        # Validate quantity
        if 'quantity' not in data:
            return jsonify({'error': 'Missing required field: quantity'}), 400
        
        quantity = data['quantity']
        if not isinstance(quantity, int) or quantity <= 0:
            return jsonify({'error': 'Quantity must be a positive integer'}), 400
        
        # Check if product exists
        product = product_repo.get_product_by_id(product_id)
        if not product:
            return jsonify({'error': 'Product not found'}), 404
        
        # Release stock
        success = product_repo.release_stock(product_id, quantity)
        
        if success:
            updated_product = product_repo.get_product_by_id(product_id)
            return jsonify({
                'message': 'Stock released successfully',
                'released': True,
                'product': updated_product.to_dict()
            }), 200
        else:
            return jsonify({
                'error': 'Failed to release stock',
                'released': False
            }), 400
            
    except Exception as e:
        logger.error(f"Error releasing stock for product {product_id}: {str(e)}")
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
    logger.info(f"Starting Inventory Service on port {INVENTORY_SERVICE_PORT}")
    app.run(host='0.0.0.0', port=INVENTORY_SERVICE_PORT, debug=True)
