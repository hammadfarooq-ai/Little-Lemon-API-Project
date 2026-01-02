# Little Lemon API

A Django REST API for managing a restaurant's menu, orders, and user roles. This API provides endpoints for customers to browse menu items, manage their cart, and place orders, while managers can manage menu items and assign delivery crew, and delivery crew can update order status.

## Features

- **Menu Management**: Browse and manage menu items with categories
- **Shopping Cart**: Add items to cart, update quantities, and clear cart
- **Order Management**: Create orders from cart, track order status
- **Role-Based Access Control**: Different permissions for Customers, Managers, and Delivery Crew
- **User Authentication**: Token-based authentication using Djoser
- **Filtering & Sorting**: Filter menu items by category and sort by price
- **User Management**: Managers can assign users to Manager or Delivery Crew groups

## Tech Stack

- **Python 3.10+**
- **Django 4.2+**
- **Django REST Framework 3.14+**
- **Djoser 2.1+** (Authentication)
- **django-cors-headers 4.0+** (CORS support)

## Installation

### Prerequisites

- Python 3.10 or higher
- pipenv (for dependency management)

### Setup Instructions

1. **Clone the repository** (if applicable) or navigate to the project directory

2. **Install dependencies using pipenv:**
   ```bash
   pipenv install
   ```

3. **Activate the virtual environment:**
   ```bash
   pipenv shell
   ```

4. **Run database migrations:**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

5. **Create a superuser:**
   ```bash
   python manage.py createsuperuser
   ```
   Follow the prompts to create an admin user.

6. **Run the development server:**
   ```bash
   python manage.py runserver
   ```

7. **Access the admin panel:**
   - URL: `http://127.0.0.1:8000/admin/`
   - Use your superuser credentials to log in

8. **Test API endpoints:**
   - Base URL: `http://127.0.0.1:8000/api/`

## User Roles

The API supports three user roles:

### 1. **Customer** (Default)
- Browse menu items and categories
- Add items to cart
- Create orders from cart
- View own orders

### 2. **Manager**
- All customer permissions
- Create, update, and delete categories
- Create, update, and delete menu items
- View all orders
- Assign delivery crew to orders
- Manage user groups (add/remove users from Manager or Delivery Crew groups)

### 3. **Delivery Crew**
- View assigned orders
- Update order status (mark as delivered)

## Authentication

The API uses **Token Authentication**. Most endpoints require authentication.

### Getting an Authentication Token

1. **Register a new user:**
   ```bash
   POST /api/auth/users/
   Content-Type: application/json
   
   {
     "username": "customer",
     "password": "customer123",
     "email": "customer@example.com"
   }
   ```

2. **Login to get a token:**
   ```bash
   POST /api/auth/token/login/
   Content-Type: application/json
   
   {
     "username": "customer",
     "password": "customer123"
   }
   ```
   
   Response:
   ```json
   {
     "auth_token": "your-token-here"
   }
   ```

3. **Use the token in requests:**
   Include the token in the `Authorization` header:
   ```
   Authorization: Token your-token-here
   ```

### Logout

```bash
POST /api/auth/token/logout/
Authorization: Token your-token-here
```

## API Endpoints

### Authentication Endpoints (Djoser)

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/api/auth/users/` | Register new user | No |
| POST | `/api/auth/token/login/` | Login and get token | No |
| POST | `/api/auth/token/logout/` | Logout | Yes |

### Categories

| Method | Endpoint | Description | Auth Required | Permissions |
|--------|----------|-------------|----------------|-------------|
| GET | `/api/categories/` | List all categories | Yes | All authenticated users |
| POST | `/api/categories/` | Create category | Yes | Manager, Admin |
| GET | `/api/categories/{id}/` | Get category details | Yes | All authenticated users |
| PUT/PATCH | `/api/categories/{id}/` | Update category | Yes | Manager, Admin |
| DELETE | `/api/categories/{id}/` | Delete category | Yes | Manager, Admin |

### Menu Items

| Method | Endpoint | Description | Auth Required | Permissions |
|--------|----------|-------------|----------------|-------------|
| GET | `/api/menu-items/` | List all menu items | Yes | All authenticated users |
| POST | `/api/menu-items/` | Create menu item | Yes | Manager, Admin |
| GET | `/api/menu-items/{id}/` | Get menu item details | Yes | All authenticated users |
| PUT/PATCH | `/api/menu-items/{id}/` | Update menu item | Yes | Manager, Admin |
| DELETE | `/api/menu-items/{id}/` | Delete menu item | Yes | Manager, Admin |

**Query Parameters for GET `/api/menu-items/`:**
- `category=<name>` - Filter by category name
- `ordering=price` - Sort by price (use `-price` for descending)
- `search=<term>` - Search in title and category

### Cart

| Method | Endpoint | Description | Auth Required | Permissions |
|--------|----------|-------------|----------------|-------------|
| GET | `/api/cart/menu-items/` | View cart items | Yes | Customer only |
| POST | `/api/cart/menu-items/` | Add item to cart | Yes | Customer only |
| DELETE | `/api/cart/menu-items/{id}/` | Remove item from cart | Yes | Customer only |
| DELETE | `/api/cart/menu-items/` | Clear entire cart | Yes | Customer only |

**Request body for POST `/api/cart/menu-items/`:**
```json
{
  "menuitem_id": 1,
  "quantity": 2
}
```

### Orders

| Method | Endpoint | Description | Auth Required | Permissions |
|--------|----------|-------------|----------------|-------------|
| GET | `/api/orders/` | List orders | Yes | All authenticated users |
| POST | `/api/orders/` | Create order from cart | Yes | Customer only |
| GET | `/api/orders/{id}/` | Get order details | Yes | Owner, Manager, Delivery Crew |
| PUT/PATCH | `/api/orders/{id}/` | Update order | Yes | Manager, Delivery Crew |

**Order List Access:**
- **Customers**: See only their own orders
- **Managers**: See all orders
- **Delivery Crew**: See only assigned orders

**Order Update:**
- **Managers**: Can assign delivery crew (`delivery_crew_id`)
- **Delivery Crew**: Can update order status (`status`: true/false)

### User Management

| Method | Endpoint | Description | Auth Required | Permissions |
|--------|----------|-------------|----------------|-------------|
| GET | `/api/groups/manager/users` | List managers | Yes | Manager, Admin |
| POST | `/api/groups/manager/users` | Add user to Manager group | Yes | Manager, Admin |
| DELETE | `/api/groups/manager/users/{userId}` | Remove from Manager group | Yes | Manager, Admin |
| GET | `/api/groups/delivery-crew/users` | List delivery crew | Yes | Manager, Admin |
| POST | `/api/groups/delivery-crew/users` | Add user to Delivery Crew group | Yes | Manager, Admin |
| DELETE | `/api/groups/delivery-crew/users/{userId}` | Remove from Delivery Crew group | Yes | Manager, Admin |

**Request body for POST `/api/groups/manager/users` or `/api/groups/delivery-crew/users`:**
```json
{
  "username": "username"
}
```

## Usage Examples

### Example 1: Browse Menu Items

```bash
# Get authentication token first
curl -X POST http://127.0.0.1:8000/api/auth/token/login/ \
  -H "Content-Type: application/json" \
  -d '{"username": "customer", "password": "customer123"}'

# Browse menu items
curl -X GET http://127.0.0.1:8000/api/menu-items/ \
  -H "Authorization: Token your-token-here"

# Filter by category
curl -X GET "http://127.0.0.1:8000/api/menu-items/?category=Main%20Course" \
  -H "Authorization: Token your-token-here"

# Sort by price
curl -X GET "http://127.0.0.1:8000/api/menu-items/?ordering=price" \
  -H "Authorization: Token your-token-here"
```

### Example 2: Add Item to Cart

```bash
curl -X POST http://127.0.0.1:8000/api/cart/menu-items/ \
  -H "Authorization: Token your-token-here" \
  -H "Content-Type: application/json" \
  -d '{
    "menuitem_id": 1,
    "quantity": 2
  }'
```

### Example 3: Create Order from Cart

```bash
curl -X POST http://127.0.0.1:8000/api/orders/ \
  -H "Authorization: Token your-token-here" \
  -H "Content-Type: application/json"
```

### Example 4: Manager Assigns Delivery Crew

```bash
curl -X PATCH http://127.0.0.1:8000/api/orders/1/ \
  -H "Authorization: Token manager-token-here" \
  -H "Content-Type: application/json" \
  -d '{
    "delivery_crew_id": 3
  }'
```

### Example 5: Delivery Crew Updates Order Status

```bash
curl -X PATCH http://127.0.0.1:8000/api/orders/1/ \
  -H "Authorization: Token delivery-crew-token-here" \
  -H "Content-Type: application/json" \
  -d '{
    "status": true
  }'
```

## Project Structure

```
Little Lemon API Project/
├── LittleLemon/              # Django project settings
│   ├── settings.py          # Project configuration
│   ├── urls.py              # Main URL routing
│   └── ...
├── LittleLemonAPI/          # Main API application
│   ├── models.py            # Database models
│   ├── views.py             # API views and logic
│   ├── serializers.py       # DRF serializers
│   ├── urls.py              # API URL routing
│   ├── permissions.py       # Custom permissions
│   └── admin.py             # Admin configuration
├── manage.py                # Django management script
├── Pipfile                  # Pipenv dependencies
└── README.md               # This file
```

## Database Models

- **Category**: Menu item categories
- **MenuItem**: Individual menu items with price and category
- **Cart**: Shopping cart items for users
- **Order**: Customer orders
- **OrderItem**: Items within an order

## Development Notes

- The project uses SQLite by default (suitable for development)
- CORS is enabled for all origins in development (configure appropriately for production)
- Token authentication is the primary authentication method
- Pagination is enabled with a page size of 10 items

## Security Considerations

⚠️ **Important for Production:**

1. Change the `SECRET_KEY` in `settings.py`
2. Set `DEBUG = False` in production
3. Configure `ALLOWED_HOSTS` appropriately
4. Restrict CORS origins (`CORS_ALLOW_ALL_ORIGINS = False`)
5. Use environment variables for sensitive settings
6. Use a production database (PostgreSQL, MySQL, etc.)
7. Implement proper SSL/TLS

## License

This project is part of a learning exercise/course project.

## Contributing

This is a project for educational purposes. Feel free to fork and modify for your own use.

