# Online Food Ordering and Delivery System

This project is a Python-based food ordering and delivery website built with Flask, SQLite, OOP concepts, and exception handling. It lets users browse a menu, add items to a cart, apply promo codes, place orders, track delivery status, and view order history.

## Features

- Browse food items by category
- Add items to a cart with quantity control
- Place orders with delivery address and phone number
- Simulated payments with `Cash on Delivery`, `Card`, or `UPI`
- Promo codes: `SAVE10` and `FLAT50`
- Delivery status flow: `Placed -> Preparing -> Out for Delivery -> Delivered`
- Order history page
- SQLite database storage
- Exception handling for invalid inputs, payments, and promo codes
- OOP design using repository and service classes

## Project Structure

```text
Playground/
|-- app.py
|-- requirements.txt
|-- templates/
|   |-- base.html
|   |-- history.html
|   |-- index.html
|   `-- track.html
`-- static/
    |-- script.js
    `-- styles.css
```

## Step-by-Step Process for Doing the Project

1. Decide the main modules of the system:
   - Menu management
   - Cart handling
   - Order placement
   - Payment processing
   - Delivery tracking
   - Order history

2. Choose the technology:
   - Python for backend logic
   - Flask for the web framework
   - SQLite for the database
   - HTML, CSS, and JavaScript for the frontend

3. Apply OOP concepts:
   - `DatabaseManager` handles database connection and table creation
   - `MenuRepository` manages food item data
   - `PromoService` applies discounts
   - `PaymentService` validates payment data
   - `OrderService` manages order creation, status tracking, and history

4. Design the database tables:
   - `menu_items`
   - `orders`
   - `order_items`
   - `order_status_log`

5. Create exception classes:
   - `ValidationError`
   - `PaymentError`
   - `PromoError`
   These help prevent incorrect order processing and improve reliability.

6. Build the frontend pages:
   - Home page for menu, cart, and checkout
   - Tracking page for delivery progress
   - History page for past orders

7. Add business rules:
   - Quantity must be between 1 and 10
   - Promo codes need minimum order amounts
   - Card and UPI payments require valid reference input
   - Delivery status cannot move backwards

8. Connect frontend and backend:
   - JavaScript manages the cart
   - Flask routes process orders and render pages
   - SQLite stores all order data

9. Test the project:
   - Try placing valid and invalid orders
   - Try wrong promo codes and wrong payment values
   - Update order status and verify tracking works
   - Check order history

10. Present the real-world use:
    - This project represents e-commerce and food-tech systems like Swiggy, Zomato, or Uber Eats, where ordering, payment, and tracking are essential.

## How to Run

1. Open a terminal in the project folder.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Start the Flask app:

```bash
python app.py
```

4. Open this address in the browser:

```text
http://127.0.0.1:5000
```

## Demo Inputs

- Promo codes:
  - `SAVE10`
  - `FLAT50`
- Card payment example:
  - `4242 4242 4242`
- UPI example:
  - `student@upi`

## Notes for Submission

- The database file is created automatically when the app runs.
- On Windows, the app stores the SQLite database in local app data by default so it avoids OneDrive SQLite locking issues.
- Menu items are seeded automatically the first time.
- Payments are simulated for academic/project purposes.
- You can explain that the project uses OOP, database management, exception handling, and web development in one complete system.
