"""
Interactive Client Application for Order & Inventory Management System
Provides menu-driven interface to test both services
"""
import sys
import os
import requests
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared.config import INVENTORY_SERVICE_URL, ORDER_SERVICE_URL

# ANSI colors for pretty output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'


def print_header(text):
    """Print section header"""
    print(f"\n{BLUE}{'='*60}{RESET}")
    print(f"{BLUE}{text.center(60)}{RESET}")
    print(f"{BLUE}{'='*60}{RESET}\n")


def print_success(text):
    """Print success message"""
    print(f"{GREEN}✓ {text}{RESET}")


def print_error(text):
    """Print error message"""
    print(f"{RED}✗ {text}{RESET}")


def print_info(text):
    """Print info message"""
    print(f"{YELLOW}ℹ {text}{RESET}")


# Inventory Service Functions
def list_products():
    """List all products from inventory"""
    print_header("Product List")
    try:
        response = requests.get(f"{INVENTORY_SERVICE_URL}/products", timeout=5)
        if response.status_code == 200:
            data = response.json()
            products = data['products']
            print(f"Total products: {data['count']}\n")
            for p in products:
                print(f"ID: {p['id']} | {p['name']}")
                print(f"  Price: Rp {p['price']:,.0f}")
                print(f"  Stock: {p['stock']} units")
                print(f"  Description: {p['description']}\n")
            return products
        else:
            print_error(f"Failed to get products: {response.status_code}")
            return []
    except Exception as e:
        print_error(f"Error connecting to Inventory Service: {str(e)}")
        return []


def get_product(product_id):
    """Get specific product details"""
    try:
        response = requests.get(f"{INVENTORY_SERVICE_URL}/products/{product_id}", timeout=5)
        if response.status_code == 200:
            return response.json()
        else:
            print_error(f"Product not found")
            return None
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return None


# Order Service Functions
def create_order(product_id, quantity, customer_name="Anonymous"):
    """Create a new order"""
    print_header("Creating Order")
    try:
        data = {
            'product_id': product_id,
            'quantity': quantity,
            'customer_name': customer_name
        }
        response = requests.post(f"{ORDER_SERVICE_URL}/orders", json=data, timeout=10)
        
        if response.status_code == 201:
            result = response.json()
            order = result['order']
            print_success("Order created successfully!")
            print(f"\nOrder ID: {order['id']}")
            print(f"Product: {order['product_name']}")
            print(f"Quantity: {order['quantity']}")
            print(f"Total: Rp {order['total_price']:,.0f}")
            print(f"Status: {order['status']}")
            return order
        else:
            error_data = response.json()
            print_error(f"Order failed: {error_data.get('error', 'Unknown error')}")
            if 'reason' in error_data:
                print_info(f"Reason: {error_data['reason']}")
            return None
    except Exception as e:
        print_error(f"Error creating order: {str(e)}")
        return None


def list_orders():
    """List all orders"""
    print_header("Order List")
    try:
        response = requests.get(f"{ORDER_SERVICE_URL}/orders", timeout=5)
        if response.status_code == 200:
            data = response.json()
            orders = data['orders']
            print(f"Total orders: {data['count']}\n")
            for o in orders:
                status_color = GREEN if o['status'] == 'CONFIRMED' else (RED if o['status'] == 'FAILED' else YELLOW)
                print(f"Order ID: {o['id']} | Status: {status_color}{o['status']}{RESET}")
                print(f"  Product: {o['product_name']} x {o['quantity']}")
                print(f"  Total: Rp {o['total_price']:,.0f}")
                print(f"  Customer: {o['customer_name']}")
                print(f"  Created: {o['created_at']}\n")
            return orders
        else:
            print_error(f"Failed to get orders: {response.status_code}")
            return []
    except Exception as e:
        print_error(f"Error connecting to Order Service: {str(e)}")
        return []


def cancel_order(order_id):
    """Cancel an order"""
    print_header(f"Cancelling Order #{order_id}")
    try:
        response = requests.delete(f"{ORDER_SERVICE_URL}/orders/{order_id}", timeout=5)
        if response.status_code == 200:
            result = response.json()
            print_success(result['message'])
            if result.get('stock_released'):
                print_info("Stock has been released back to inventory")
            return True
        else:
            error_data = response.json()
            print_error(f"Failed to cancel: {error_data.get('error', 'Unknown error')}")
            return False
    except Exception as e:
        print_error(f"Error cancelling order: {str(e)}")
        return False


# Demo Scenarios
def demo_happy_path():
    """Demo: Successful order flow"""
    print_header("DEMO: Happy Path (Successful Order)")
    print_info("Step 1: List available products")
    products = list_products()
    if not products:
        return
    
    input("\nPress Enter to continue...")
    print_info("Step 2: Create order for Laptop (2 units)")
    order = create_order(product_id=1, quantity=2, customer_name="Demo User")
    
    input("\nPress Enter to continue...")
    print_info("Step 3: Verify order was created")
    list_orders()
    
    print_success("Demo completed! Order was successfully created and stock was reserved.")


def demo_insufficient_stock():
    """Demo: Order fails due to insufficient stock"""
    print_header("DEMO: Insufficient Stock")
    print_info("Attempting to order 100 units of Laptop (only 10 available)")
    order = create_order(product_id=1, quantity=100, customer_name="Demo User")
    
    if not order:
        print_success("Demo completed! Order was correctly rejected due to insufficient stock.")


def demo_cancel_order():
    """Demo: Cancel order and release stock"""
    print_header("DEMO: Cancel Order")
    print_info("Step 1: Create an order")
    order = create_order(product_id=2, quantity=5, customer_name="Demo User")
    
    if order:
        input("\nPress Enter to continue...")
        print_info("Step 2: Cancel the order")
        cancel_order(order['id'])
        
        input("\nPress Enter to continue...")
        print_info("Step 3: Verify stock was released")
        list_products()
        
        print_success("Demo completed! Order cancelled and stock released.")


def check_services():
    """Check if both services are running"""
    print_header("Service Health Check")
    
    # Check Inventory Service
    try:
        response = requests.get(f"{INVENTORY_SERVICE_URL}/health", timeout=3)
        if response.status_code == 200:
            print_success("Inventory Service is running")
        else:
            print_error("Inventory Service returned error")
    except:
        print_error("Cannot connect to Inventory Service")
        print_info(f"Make sure it's running on {INVENTORY_SERVICE_URL}")
    
    # Check Order Service
    try:
        response = requests.get(f"{ORDER_SERVICE_URL}/health", timeout=3)
        if response.status_code == 200:
            print_success("Order Service is running")
        else:
            print_error("Order Service returned error")
    except:
        print_error("Cannot connect to Order Service")
        print_info(f"Make sure it's running on {ORDER_SERVICE_URL}")


def show_menu():
    """Display main menu"""
    print(f"\n{BLUE}╔{'═'*58}╗{RESET}")
    print(f"{BLUE}║{' '*58}║{RESET}")
    print(f"{BLUE}║{'Order & Inventory Management System'.center(58)}║{RESET}")
    print(f"{BLUE}║{'Interactive Client'.center(58)}║{RESET}")
    print(f"{BLUE}║{' '*58}║{RESET}")
    print(f"{BLUE}╚{'═'*58}╝{RESET}\n")
    
    print("INVENTORY SERVICE:")
    print("  1. List all products")
    print("  2. Get product details")
    
    print("\nORDER SERVICE:")
    print("  3. Create new order")
    print("  4. List all orders")
    print("  5. Cancel order")
    
    print("\nDEMO SCENARIOS:")
    print("  6. Demo: Happy path (successful order)")
    print("  7. Demo: Insufficient stock")
    print("  8. Demo: Cancel order")
    
    print("\nSYSTEM:")
    print("  9. Check service health")
    print("  0. Exit")
    print()


def main():
    """Main application loop"""
    print_header("Welcome to Order & Inventory Management System")
    print_info("Make sure both services are running before using this client")
    
    while True:
        show_menu()
        choice = input("Enter your choice: ").strip()
        
        if choice == '1':
            list_products()
        elif choice == '2':
            product_id = input("Enter product ID: ").strip()
            if product_id.isdigit():
                get_product(int(product_id))
        elif choice == '3':
            product_id = input("Enter product ID: ").strip()
            quantity = input("Enter quantity: ").strip()
            customer_name = input("Enter customer name (or press Enter for Anonymous): ").strip()
            if product_id.isdigit() and quantity.isdigit():
                create_order(int(product_id), int(quantity), customer_name or "Anonymous")
        elif choice == '4':
            list_orders()
        elif choice == '5':
            order_id = input("Enter order ID to cancel: ").strip()
            if order_id.isdigit():
                cancel_order(int(order_id))
        elif choice == '6':
            demo_happy_path()
        elif choice == '7':
            demo_insufficient_stock()
        elif choice == '8':
            demo_cancel_order()
        elif choice == '9':
            check_services()
        elif choice == '0':
            print_success("Thank you for using the system. Goodbye!")
            break
        else:
            print_error("Invalid choice. Please try again.")
        
        input("\nPress Enter to continue...")


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print_info("\n\nExiting gracefully...")
