"""
Shared configuration for the distributed Order & Inventory Management System
"""

# Service URLs
INVENTORY_SERVICE_URL = "http://localhost:5000"
ORDER_SERVICE_URL = "http://localhost:5001"

# Service Ports
INVENTORY_SERVICE_PORT = 5000
ORDER_SERVICE_PORT = 5001

# Database paths
INVENTORY_DB_PATH = "inventory.db"
ORDER_DB_PATH = "orders.db"

# Request timeout (seconds)
REQUEST_TIMEOUT = 10

# Logging configuration
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
