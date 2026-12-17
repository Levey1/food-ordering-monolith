import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-food-ordering")

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "food_ordering.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS restaurants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            location TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS menu_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            restaurant_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (restaurant_id) REFERENCES restaurants (id)
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT NOT NULL,
            total REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'Confirmed'
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            item_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders (id)
        );
        """
    )

    count = db.execute("SELECT COUNT(*) FROM restaurants").fetchone()[0]
    if count == 0:
        restaurants = [
            ("Campus Cafe", "Karunya Campus"),
            ("Spice Garden", "Main Block"),
            ("Byte Bites", "Hostel Road"),
        ]
        db.executemany(
            "INSERT INTO restaurants (name, location) VALUES (?, ?)", restaurants
        )
        menu = [
            (1, "Veg Sandwich", 60.0),
            (1, "Cold Coffee", 50.0),
            (1, "Masala Maggi", 45.0),
            (2, "Paneer Biryani", 140.0),
            (2, "Chicken Fried Rice", 150.0),
            (2, "Fresh Lime Soda", 35.0),
            (3, "Cheese Burger", 95.0),
            (3, "French Fries", 65.0),
            (3, "Chocolate Shake", 80.0),
        ]
        db.executemany(
            "INSERT INTO menu_items (restaurant_id, name, price) VALUES (?, ?, ?)", menu
        )
        db.commit()

    db.close()


@app.route("/")
def home():
    db = get_db()
    restaurants = db.execute("SELECT * FROM restaurants").fetchall()
    db.close()
    return render_template("home.html", restaurants=restaurants)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        if name and email:
            db = get_db()
            db.execute(
                "INSERT OR IGNORE INTO users (name, email) VALUES (?, ?)", (name, email)
            )
            db.commit()
            db.close()
            session["user_name"] = name
            flash(f"Welcome, {name}!")
            return redirect(url_for("home"))
        flash("Please enter both name and email.")
    return render_template("register.html")


@app.route("/menu/<int:restaurant_id>")
def menu(restaurant_id):
    db = get_db()
    restaurant = db.execute(
        "SELECT * FROM restaurants WHERE id = ?", (restaurant_id,)
    ).fetchone()
    items = db.execute(
        "SELECT * FROM menu_items WHERE restaurant_id = ?", (restaurant_id,)
    ).fetchall()
    db.close()
    if not restaurant:
        return "Restaurant not found", 404
    return render_template("menu.html", restaurant=restaurant, items=items)


@app.route("/add-to-cart/<int:item_id>", methods=["POST"])
def add_to_cart(item_id):
    db = get_db()
    item = db.execute("SELECT * FROM menu_items WHERE id = ?", (item_id,)).fetchone()
    db.close()
    if not item:
        return "Item not found", 404

    cart = session.get("cart", {})
    key = str(item_id)
    if key in cart:
        cart[key]["quantity"] += 1
    else:
        cart[key] = {
            "id": item["id"],
            "name": item["name"],
            "price": item["price"],
            "quantity": 1,
        }
    session["cart"] = cart
    flash(f"Added {item['name']} to cart.")
    return redirect(url_for("menu", restaurant_id=item["restaurant_id"]))


@app.route("/cart")
def cart():
    cart_data = session.get("cart", {})
    total = sum(v["price"] * v["quantity"] for v in cart_data.values())
    return render_template("cart.html", cart=cart_data, total=total)


@app.route("/clear-cart", methods=["POST"])
def clear_cart():
    session.pop("cart", None)
    flash("Cart cleared.")
    return redirect(url_for("cart"))


@app.route("/place-order", methods=["POST"])
def place_order():
    cart_data = session.get("cart", {})
    if not cart_data:
        flash("Your cart is empty.")
        return redirect(url_for("cart"))

    user_name = session.get("user_name", "Guest User")
    total = sum(v["price"] * v["quantity"] for v in cart_data.values())

    db = get_db()
    cur = db.execute(
        "INSERT INTO orders (user_name, total, status) VALUES (?, ?, ?)",
        (user_name, total, "Preparing"),
    )
    order_id = cur.lastrowid
    for v in cart_data.values():
        db.execute(
            "INSERT INTO order_items (order_id, item_name, quantity, price) VALUES (?, ?, ?, ?)",
            (order_id, v["name"], v["quantity"], v["price"]),
        )
    db.commit()
    db.close()

    session.pop("cart", None)
    flash(f"Order #{order_id} placed successfully!")
    return redirect(url_for("order_detail", order_id=order_id))


@app.route("/orders")
def orders():
    db = get_db()
    all_orders = db.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    db.close()
    return render_template("orders.html", orders=all_orders)


@app.route("/orders/<int:order_id>")
def order_detail(order_id):
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    items = db.execute(
        "SELECT * FROM order_items WHERE order_id = ?", (order_id,)
    ).fetchall()
    db.close()
    if not order:
        return "Order not found", 404
    return render_template("order_detail.html", order=order, items=items)


init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", debug=False, port=port)
