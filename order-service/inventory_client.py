"""
Client for communicating with Inventory Service
Handles all HTTP requests to the Inventory Service API
"""
import sys
import os
import logging
import requests
from requests.exceptions import RequestException, Timeout, ConnectionError

# Add parent directory to path to import shared config
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared.config import INVENTORY_SERVICE_URL, REQUEST_TIMEOUT

logger = logging.getLogger(__name__)


class InventoryServiceError(Exception):
    """Custom exception for Inventory Service errors"""
    pass


class InventoryClient:
    """Client for interacting with Inventory Service"""
    
    def __init__(self, base_url=INVENTORY_SERVICE_URL, timeout=REQUEST_TIMEOUT):
        self.base_url = base_url
        self.timeout = timeout
        logger.info(f"Initialized InventoryClient with base URL: {base_url}")
    
    def _make_request(self, method, endpoint, data=None):
        """
        Make HTTP request to Inventory Service
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            data: Optional request body data
            
        Returns:
            Response JSON data
            
        Raises:
            InventoryServiceError: If request fails
        """
        url = f"{self.base_url}{endpoint}"
        
        try:
            logger.debug(f"{method} request to {url}")
            
            if method == 'GET':
                response = requests.get(url, timeout=self.timeout)
            elif method == 'POST':
                response = requests.post(url, json=data, timeout=self.timeout)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            # Log response status
            logger.debug(f"Response status: {response.status_code}")
            
            # Check if request was successful
            if response.status_code in [200, 201]:
                return response.json()
            elif response.status_code == 400:
                # Bad request - return error details
                error_data = response.json()
                logger.warning(f"Bad request to {url}: {error_data}")
                raise InventoryServiceError(error_data.get('error', 'Bad request'))
            elif response.status_code == 404:
                logger.warning(f"Resource not found: {url}")
                raise InventoryServiceError("Product not found")
            else:
                logger.error(f"Unexpected status code {response.status_code}")
                raise InventoryServiceError(f"Request failed with status {response.status_code}")
                
        except Timeout:
            logger.error(f"Request timeout to {url}")
            raise InventoryServiceError("Inventory Service request timeout")
        except ConnectionError:
            logger.error(f"Connection error to {url}")
            raise InventoryServiceError("Cannot connect to Inventory Service")
        except RequestException as e:
            logger.error(f"Request error to {url}: {str(e)}")
            raise InventoryServiceError(f"Request failed: {str(e)}")
    
    def health_check(self):
        """
        Check if Inventory Service is healthy
        
        Returns:
            True if service is healthy, False otherwise
        """
        try:
            response = self._make_request('GET', '/health')
            return response.get('status') == 'healthy'
        except InventoryServiceError:
            return False
    
    def get_product(self, product_id):
        """
        Get product details by ID
        
        Args:
            product_id: Product ID
            
        Returns:
            Product data dictionary
            
        Raises:
            InventoryServiceError: If request fails
        """
        return self._make_request('GET', f'/products/{product_id}')
    
    def get_all_products(self):
        """
        Get all products from inventory
        
        Returns:
            Dictionary with 'products' list and 'count'
            
        Raises:
            InventoryServiceError: If request fails
        """
        return self._make_request('GET', '/products')
    
    def reserve_stock(self, product_id, quantity):
        """
        Reserve stock for an order
        
        Args:
            product_id: Product ID
            quantity: Quantity to reserve
            
        Returns:
            Dictionary with reservation result
            
        Raises:
            InventoryServiceError: If reservation fails
        """
        logger.info(f"Reserving {quantity} units of product {product_id}")
        data = {'quantity': quantity}
        return self._make_request('POST', f'/products/{product_id}/reserve', data)
    
    def release_stock(self, product_id, quantity):
        """
        Release reserved stock (e.g., when order is cancelled)
        
        Args:
            product_id: Product ID
            quantity: Quantity to release
            
        Returns:
            Dictionary with release result
            
        Raises:
            InventoryServiceError: If release fails
        """
        logger.info(f"Releasing {quantity} units of product {product_id}")
        data = {'quantity': quantity}
        return self._make_request('POST', f'/products/{product_id}/release', data)
