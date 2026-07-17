# Sistem Manajemen Pesanan & Inventori Terdistribusi

Sistem manajemen pesanan dan inventori berbasis mikroservice yang dibangun menggunakan Flask. Sistem ini mendemonstrasikan komunikasi antar-service, manajemen transaksi terdistribusi, dan reservasi stok dalam arsitektur mikroservice.

## 📋 Daftar Isi

- [Gambaran Umum](#gambaran-umum)
- [Arsitektur](#arsitektur)
- [Fitur](#fitur)
- [Prasyarat](#prasyarat)
- [Instalasi](#instalasi)
- [Menjalankan Aplikasi](#menjalankan-aplikasi)
- [Dokumentasi API](#dokumentasi-api)
- [Penggunaan Client](#penggunaan-client)
- [Struktur Project](#struktur-project)
- [Teknologi yang Digunakan](#teknologi-yang-digunakan)
- [Contoh Penggunaan](#contoh-penggunaan)

## 🎯 Gambaran Umum

Sistem ini terdiri dari dua mikroservice independen yang berkomunikasi melalui REST API:

1. **Inventory Service** - Mengelola data produk dan stok inventori
2. **Order Service** - Mengelola pesanan pelanggan dan berkomunikasi dengan Inventory Service

Sistem ini mengimplementasikan pola transaksi terdistribusi dua-fase untuk memastikan konsistensi data antara service order dan inventori.

## 🏗️ Arsitektur

```
┌─────────────────┐
│     Client      │
│  (Interactive)  │
└────────┬────────┘
         │
         ├──────────────────┬──────────────────┐
         │                  │                  │
         ▼                  ▼                  │
┌─────────────────┐  ┌─────────────────┐     │
│ Order Service   │  │ Inventory Svc   │     │
│   Port: 5001    │◄─┤   Port: 5000    │     │
│  orders.db      │  │  inventory.db   │     │
└─────────────────┘  └─────────────────┘     │
         │                                    │
         └────────────────────────────────────┘
              Komunikasi REST API
```

### Alur Proses Order (Two-Phase)

1. **Client** mengirim request pembuatan order ke Order Service
2. **Order Service** mengambil detail produk dari Inventory Service
3. **Order Service** membuat order dengan status `PENDING`
4. **Order Service** meminta Inventory Service untuk reservasi stok
5. **Inventory Service** memeriksa ketersediaan stok:
   - Jika stok cukup: kurangi stok dan return success
   - Jika stok tidak cukup: return error
6. **Order Service** update status order:
   - Success: status menjadi `CONFIRMED`
   - Failed: status menjadi `FAILED`

## ✨ Fitur

### Inventory Service
- ✅ Manajemen produk (CRUD operations)
- ✅ Reservasi stok untuk pesanan
- ✅ Release stok saat pesanan dibatalkan
- ✅ Validasi ketersediaan stok
- ✅ Health check endpoint

### Order Service
- ✅ Pembuatan pesanan dengan validasi stok real-time
- ✅ Daftar semua pesanan dengan filter status
- ✅ Pembatalan pesanan dengan automatic stock release
- ✅ Integrasi dengan Inventory Service
- ✅ Status tracking (PENDING, CONFIRMED, FAILED)
- ✅ Health check dengan status Inventory Service

### Client Application
- ✅ Menu interaktif berbasis terminal
- ✅ Operasi lengkap untuk kedua service
- ✅ Demo scenarios (happy path, insufficient stock, cancel order)
- ✅ Output berwarna untuk kemudahan penggunaan
- ✅ Service health monitoring

## 📦 Prasyarat

- Python 3.8 atau lebih tinggi
- pip (Python package manager)
- Virtual environment (disarankan)

## 🚀 Instalasi

### 1. Clone Repository

```bash
git clone <repository-url>
cd apps
```

### 2. Buat Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r Requirements/requirements.txt
```

Dependencies yang dibutuhkan:
- Flask==2.3.3
- Werkzeug==2.3.7
- requests==2.31.0

## 🏃 Menjalankan Aplikasi

### Menjalankan Kedua Service

Anda memerlukan **3 terminal** untuk menjalankan sistem lengkap:

#### Terminal 1: Inventory Service

```bash
cd inventory-service
python app.py
```

Output:
```
INFO - Starting Inventory Service on port 5000
 * Running on http://x.x.x.x:5000
```

#### Terminal 2: Order Service

```bash
cd order-service
python app.py
```

Output:
```
INFO - Starting Order Service on port 5001
INFO - Checking connection to Inventory Service...
INFO - ✓ Successfully connected to Inventory Service
 * Running on http://x.x.x.x:5001
```

#### Terminal 3: Client Application

```bash
cd client
python client.py
```

### Verifikasi Service Berjalan

Buka browser atau gunakan curl untuk mengecek health endpoints:

```bash
# Check Inventory Service
curl http://localhost:5000/health

# Check Order Service
curl http://localhost:5001/health
```

## 📚 Dokumentasi API

### Inventory Service (Port 5000)

#### 1. Health Check
```http
GET /health
```

Response:
```json
{
  "status": "healthy",
  "service": "inventory-service"
}
```

#### 2. Get All Products
```http
GET /products
```

Response:
```json
{
  "products": [
    {
      "id": 1,
      "name": "Laptop",
      "description": "High-performance laptop",
      "price": 15000000,
      "stock": 10,
      "created_at": "2024-01-01 10:00:00"
    }
  ],
  "count": 1
}
```

#### 3. Get Product by ID
```http
GET /products/{product_id}
```

Response:
```json
{
  "id": 1,
  "name": "Laptop",
  "description": "High-performance laptop",
  "price": 15000000,
  "stock": 10,
  "created_at": "2024-01-01 10:00:00"
}
```

#### 4. Create Product
```http
POST /products
Content-Type: application/json

{
  "name": "Mouse Gaming",
  "description": "Wireless gaming mouse",
  "price": 500000,
  "stock": 50
}
```

#### 5. Reserve Stock
```http
POST /products/{product_id}/reserve
Content-Type: application/json

{
  "quantity": 2
}
```

Response (Success):
```json
{
  "message": "Stock reserved successfully",
  "reserved": true,
  "product": { ... }
}
```

Response (Insufficient Stock):
```json
{
  "error": "Insufficient stock",
  "reserved": false,
  "available_stock": 5,
  "requested": 10
}
```

#### 6. Release Stock
```http
POST /products/{product_id}/release
Content-Type: application/json

{
  "quantity": 2
}
```

### Order Service (Port 5001)

#### 1. Health Check
```http
GET /health
```

Response:
```json
{
  "status": "healthy",
  "service": "order-service",
  "inventory_service": "reachable"
}
```

#### 2. Get All Orders
```http
GET /orders
GET /orders?status=CONFIRMED
```

Response:
```json
{
  "orders": [
    {
      "id": 1,
      "product_id": 1,
      "product_name": "Laptop",
      "quantity": 2,
      "price_per_unit": 15000000,
      "total_price": 30000000,
      "customer_name": "John Doe",
      "status": "CONFIRMED",
      "created_at": "2024-01-01 10:30:00"
    }
  ],
  "count": 1
}
```

#### 3. Get Order by ID
```http
GET /orders/{order_id}
```

#### 4. Create Order
```http
POST /orders
Content-Type: application/json

{
  "product_id": 1,
  "quantity": 2,
  "customer_name": "John Doe"
}
```

Response (Success):
```json
{
  "message": "Order created successfully",
  "order": {
    "id": 1,
    "product_id": 1,
    "product_name": "Laptop",
    "quantity": 2,
    "total_price": 30000000,
    "status": "CONFIRMED",
    ...
  }
}
```

Response (Failed - Insufficient Stock):
```json
{
  "error": "Failed to create order",
  "reason": "Insufficient stock",
  "order": {
    "id": 1,
    "status": "FAILED",
    ...
  }
}
```

#### 5. Cancel Order
```http
DELETE /orders/{order_id}
```

Response:
```json
{
  "message": "Order cancelled successfully",
  "order_id": 1,
  "stock_released": true
}
```

## 💻 Penggunaan Client

Client application menyediakan interface interaktif untuk menguji semua fungsi sistem.

### Menu Utama

```
╔══════════════════════════════════════════════════════════╗
║                                                          ║
║        Order & Inventory Management System               ║
║                 Interactive Client                       ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝

INVENTORY SERVICE:
  1. List all products
  2. Get product details

ORDER SERVICE:
  3. Create new order
  4. List all orders
  5. Cancel order

DEMO SCENARIOS:
  6. Demo: Happy path (successful order)
  7. Demo: Insufficient stock
  8. Demo: Cancel order

SYSTEM:
  9. Check service health
  0. Exit
```

### Contoh Interaksi

#### Membuat Order Baru
1. Pilih opsi `3` (Create new order)
2. Masukkan product ID (misal: `1`)
3. Masukkan quantity (misal: `2`)
4. Masukkan nama customer (misal: `John Doe`)
5. Sistem akan:
   - Validasi produk di Inventory Service
   - Cek ketersediaan stok
   - Reservasi stok jika tersedia
   - Buat order dengan status CONFIRMED/FAILED

#### Menjalankan Demo Scenarios

**Happy Path Demo:**
- Pilih opsi `6`
- Menampilkan alur sukses pembuatan order
- Menunjukkan reservasi stok berhasil

**Insufficient Stock Demo:**
- Pilih opsi `7`
- Mencoba order dengan quantity melebihi stok
- Menunjukkan handling error yang proper

**Cancel Order Demo:**
- Pilih opsi `8`
- Membuat order kemudian membatalkannya
- Menunjukkan stok dikembalikan ke inventory

## 📁 Struktur Project

```
apps/
├── client/
│   └── client.py                    # Aplikasi client interaktif
├── inventory-service/
│   ├── app.py                       # Flask app untuk Inventory Service
│   ├── database.py                  # Database connection handler
│   ├── models.py                    # Product model dan repository
│   └── inventory.db                 # SQLite database (auto-generated)
├── order-service/
│   ├── app.py                       # Flask app untuk Order Service
│   ├── database.py                  # Database connection handler
│   ├── models.py                    # Order model dan repository
│   ├── inventory_client.py          # Client untuk komunikasi dengan Inventory Service
│   └── orders.db                    # SQLite database (auto-generated)
├── shared/
│   └── config.py                    # Konfigurasi bersama (URLs, ports, dll)
├── Requirements/
│   └── requirements.txt             # Python dependencies
└── README.md                        # Dokumentasi project
```

### Penjelasan File Penting

- **[`shared/config.py`](shared/config.py)** - Konfigurasi terpusat untuk service URLs, ports, dan database paths
- **[`inventory-service/app.py`](inventory-service/app.py:197)** - REST API endpoints untuk manajemen inventori
- **[`inventory-service/models.py`](inventory-service/models.py)** - Product model dengan operasi [`reserve_stock()`](inventory-service/models.py) dan [`release_stock()`](inventory-service/models.py)
- **[`order-service/app.py`](order-service/app.py:217)** - REST API endpoints untuk manajemen order
- **[`order-service/inventory_client.py`](order-service/inventory_client.py)** - HTTP client untuk komunikasi dengan Inventory Service
- **[`order-service/models.py`](order-service/models.py)** - Order model dengan status tracking (PENDING, CONFIRMED, FAILED)
- **[`client/client.py`](client/client.py:309)** - CLI application dengan menu interaktif

## 🛠️ Teknologi yang Digunakan

- **Python 3.8+** - Bahasa pemrograman
- **Flask 2.3.3** - Web framework untuk REST API
- **SQLite** - Database relasional embedded
- **Requests 2.31.0** - HTTP client untuk inter-service communication
- **Logging** - Built-in Python logging untuk monitoring

### Pattern & Konsep

- **Microservices Architecture** - Service terpisah dengan tanggung jawab spesifik
- **REST API** - Komunikasi antar-service menggunakan HTTP/JSON
- **Repository Pattern** - Abstraksi akses database
- **Two-Phase Commit** - Transaksi terdistribusi untuk konsistensi data
- **Health Check Endpoints** - Monitoring status service
- **Graceful Error Handling** - Proper error responses dan logging

## 📖 Contoh Penggunaan

### Menggunakan curl

#### Membuat Produk Baru
```bash
curl -X POST http://localhost:5000/products \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Keyboard Mechanical",
    "description": "RGB mechanical keyboard",
    "price": 1200000,
    "stock": 25
  }'
```

#### Membuat Order
```bash
curl -X POST http://localhost:5001/orders \
  -H "Content-Type: application/json" \
  -d '{
    "product_id": 1,
    "quantity": 2,
    "customer_name": "Jane Smith"
  }'
```

#### Cek Semua Orders
```bash
curl http://localhost:5001/orders
```

#### Cancel Order
```bash
curl -X DELETE http://localhost:5001/orders/1
```

### Menggunakan Python Requests

```python
import requests

# Get all products
response = requests.get('http://localhost:5000/products')
products = response.json()
print(f"Total products: {products['count']}")

# Create order
order_data = {
    'product_id': 1,
    'quantity': 2,
    'customer_name': 'Test User'
}
response = requests.post('http://localhost:5001/orders', json=order_data)
if response.status_code == 201:
    order = response.json()['order']
    print(f"Order created: {order['id']}")
else:
    print(f"Order failed: {response.json()}")
```

## 🔍 Testing & Debugging

### Melihat Logs

Kedua service menggunakan Python logging dengan level INFO. Log akan menampilkan:
- Request yang masuk
- Operasi database
- Komunikasi antar-service
- Error dan warning

### Common Issues

#### Order Service tidak bisa connect ke Inventory Service
```
✗ Cannot connect to Inventory Service
```
**Solusi:** Pastikan Inventory Service sudah berjalan di port 5000

#### Database Error
```
sqlite3.OperationalError: no such table
```
**Solusi:** Database akan dibuat otomatis saat service pertama kali dijalankan. Hapus file `.db` dan restart service.

#### Port Already in Use
```
OSError: [Errno 98] Address already in use
```
**Solusi:** 
- Kill proses yang menggunakan port tersebut
- Atau ubah port di [`shared/config.py`](shared/config.py:10)

### Testing Scenarios

1. **Normal Order Flow** - Product tersedia, order berhasil
2. **Insufficient Stock** - Product ada tapi stok tidak cukup
3. **Product Not Found** - Product ID tidak ditemukan
4. **Order Cancellation** - Cancel order dan verify stock dikembalikan
5. **Service Unavailable** - Order Service berjalan tapi Inventory Service mati

## 📝 Catatan Pengembangan

### Database Schema

**Products Table (inventory.db):**
```sql
CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    price REAL NOT NULL,
    stock INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
```

**Orders Table (orders.db):**
```sql
CREATE TABLE orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    product_name TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    price_per_unit REAL NOT NULL,
    total_price REAL NOT NULL,
    customer_name TEXT,
    status TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
```

### Status Order

- **PENDING** - Order baru dibuat, menunggu reservasi stok
- **CONFIRMED** - Stok berhasil direservasi, order dikonfirmasi
- **FAILED** - Gagal reservasi stok (stok tidak cukup atau service error)

### Pengembangan Lebih Lanjut

Fitur yang bisa ditambahkan:
- [ ] Authentication & Authorization
- [ ] Payment processing
- [ ] Order history tracking
- [ ] Product categories
- [ ] Search & filter products
- [ ] Pagination untuk list endpoints
- [ ] Rate limiting
- [ ] Circuit breaker pattern
- [ ] Docker containerization
- [ ] Unit & integration tests
- [ ] API documentation dengan Swagger/OpenAPI
- [ ] Message queue untuk komunikasi async (RabbitMQ/Kafka)

## 📄 Lisensi

Project ini dibuat untuk keperluan pembelajaran sistem terdistribusi.

## 👥 Kontributor

Project ini dibuat sebagai bagian dari mata kuliah Sistem Terdistribusi.

---

**Happy Coding! 🚀**
