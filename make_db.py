"""Creates a sample textile shop database called shop.db (made-up data)."""
import random
import sqlite3
from datetime import date, timedelta

random.seed(42)  # same data every time, so test results are repeatable
con = sqlite3.connect("shop.db")
cur = con.cursor()

cur.executescript("""
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;
CREATE TABLE customers (customer_id INTEGER PRIMARY KEY, name TEXT, city TEXT);
CREATE TABLE products (product_id INTEGER PRIMARY KEY, name TEXT, category TEXT,
                       price REAL, stock INTEGER);
CREATE TABLE orders (order_id INTEGER PRIMARY KEY,
                     customer_id INTEGER REFERENCES customers(customer_id),
                     order_date TEXT, payment_method TEXT);
CREATE TABLE order_items (order_id INTEGER REFERENCES orders(order_id),
                          product_id INTEGER REFERENCES products(product_id),
                          quantity INTEGER, unit_price REAL);
""")

names = ["Anitha", "Bala", "Charu", "Deepak", "Divya", "Farook", "Gayathri", "Hari",
         "Indu", "Jeeva", "Kavya", "Karthik", "Lakshmi", "Manoj", "Meena", "Naveen",
         "Priya", "Rahul", "Revathi", "Sanjay", "Selvi", "Suresh", "Uma", "Vignesh"]
cities = ["Chennai", "Madurai", "Coimbatore", "Salem", "Tiruvannamalai"]
for i, n in enumerate(names, 1):
    cur.execute("INSERT INTO customers VALUES (?,?,?)", (i, n, random.choice(cities)))

products = [("Kanchipuram Silk Saree", "Saree", 8500), ("Cotton Saree", "Saree", 900),
            ("Banarasi Saree", "Saree", 6200), ("Men Cotton Shirt", "Men", 750),
            ("Silk Dhoti", "Men", 1400), ("Formal Trousers", "Men", 1100),
            ("Churidar Set", "Women", 1600), ("Kurti", "Women", 650),
            ("Kids Frock", "Kids", 550), ("Kids Shirt", "Kids", 400),
            ("Bedsheet", "Home", 800), ("Bath Towel", "Home", 300)]
for i, (n, c, p) in enumerate(products, 1):
    cur.execute("INSERT INTO products VALUES (?,?,?,?,?)",
                (i, n, c, p, random.randint(5, 100)))

for order_id in range(1, 301):
    day = date(2026, 1, 1) + timedelta(days=random.randint(0, 333))
    cur.execute("INSERT INTO orders VALUES (?,?,?,?)",
                (order_id, random.randint(1, 22), day.isoformat(),
                 random.choice(["UPI", "Cash", "Card"])))
    for pid in random.sample(range(1, 13), random.randint(1, 3)):
        cur.execute("INSERT INTO order_items VALUES (?,?,?,?)",
                    (order_id, pid, random.randint(1, 4), products[pid - 1][2]))

con.commit()
con.close()
print("shop.db created")
