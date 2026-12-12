import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
from db import get_conn, init_db

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-in-env")

# Custom Prometheus metric: tracks confirmed dabba orders by diet type and chef
ORDERS_TOTAL = Counter(
    "gharkadabba_orders_total",
    "Total number of confirmed home-cooked dabba orders",
    ["diet_type", "chef_name"],
)


@app.route("/health", methods=["GET"])
def health():
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT 1 AS ok;")
        cur.fetchone()
        cur.close()
        conn.close()
        return jsonify({"status": "healthy", "database": "connected"}), 200
    except Exception as exc:
        return jsonify({"status": "unhealthy", "database": "disconnected", "error": str(exc)}), 500


@app.route("/metrics", methods=["GET"])
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


@app.route("/", methods=["GET"])
def index():
    diet_filter = request.args.get("diet", "All")
    conn = get_conn()
    cur = conn.cursor()
    if diet_filter in ("Veg", "Non-Veg"):
        cur.execute("SELECT * FROM menus WHERE diet_type = %s ORDER BY id ASC;", (diet_filter,))
    else:
        cur.execute("SELECT * FROM menus ORDER BY id ASC;")
        diet_filter = "All"
    menus = cur.fetchall()

    cur.execute("""
        SELECT o.id, o.customer_name, o.quantity, o.total_inr, o.status, m.dish_title, m.chef_name
        FROM orders o
        JOIN menus m ON o.menu_id = m.id
        ORDER BY o.id DESC
        LIMIT 10;
    """)
    recent_orders = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("index.html", menus=menus, recent_orders=recent_orders, diet_filter=diet_filter)


@app.route("/order", methods=["POST"])
def place_order():
    menu_id = request.form.get("menu_id", type=int)
    customer_name = (request.form.get("customer_name") or "").strip()
    customer_phone = (request.form.get("customer_phone") or "").strip()
    quantity = request.form.get("quantity", type=int, default=1)

    if not menu_id or not customer_name or not customer_phone or quantity < 1:
        flash("Please enter your name, phone number, and a valid quantity.", "error")
        return redirect(url_for("index"))

    conn = get_conn()
    try:
        cur = conn.cursor()
        # Lock this menu row until the transaction commits or rolls back
        cur.execute("SELECT * FROM menus WHERE id = %s FOR UPDATE;", (menu_id,))
        menu = cur.fetchone()

        if not menu:
            conn.rollback()
            flash("Menu item not found.", "error")
            return redirect(url_for("index"))

        if menu["portions_left"] < quantity:
            conn.rollback()
            flash(f"Only {menu['portions_left']} dabba(s) left for {menu['dish_title']}.", "error")
            return redirect(url_for("index"))

        new_portions = menu["portions_left"] - quantity
        total_inr = menu["price_inr"] * quantity

        cur.execute(
            "UPDATE menus SET portions_left = %s WHERE id = %s;",
            (new_portions, menu_id),
        )
        cur.execute(
            """
            INSERT INTO orders (menu_id, customer_name, customer_phone, quantity, total_inr, status)
            VALUES (%s, %s, %s, %s, %s, 'Confirmed')
            RETURNING id;
            """,
            (menu_id, customer_name, customer_phone, quantity, total_inr),
        )
        conn.commit()
        ORDERS_TOTAL.labels(diet_type=menu["diet_type"], chef_name=menu["chef_name"]).inc(quantity)
        flash(f"Booked {quantity} x {menu['dish_title']} (₹{total_inr}). {new_portions} left.", "success")
    except Exception as exc:
        conn.rollback()
        flash(f"Could not complete order: {exc}", "error")
    finally:
        cur.close()
        conn.close()

    return redirect(url_for("index"))


@app.route("/chef", methods=["GET", "POST"])
def chef_portal():
    conn = get_conn()
    cur = conn.cursor()

    if request.method == "POST":
        chef_name = (request.form.get("chef_name") or "").strip()
        locality = (request.form.get("locality") or "").strip()
        fssai_no = (request.form.get("fssai_no") or "").strip()
        dish_title = (request.form.get("dish_title") or "").strip()
        description = (request.form.get("description") or "").strip()
        diet_type = request.form.get("diet_type", "Veg")
        price_inr = request.form.get("price_inr", type=int, default=0)
        portions_left = request.form.get("portions_left", type=int, default=0)
        cutoff_time = (request.form.get("cutoff_time") or "11:00 AM").strip()

        if not all([chef_name, locality, fssai_no, dish_title, description]) or price_inr <= 0 or portions_left < 0:
            flash("Please fill all kitchen & menu fields with valid numbers.", "error")
        else:
            cur.execute(
                """
                INSERT INTO menus (chef_name, locality, fssai_no, dish_title, description, diet_type, price_inr, portions_left, cutoff_time)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
                """,
                (chef_name, locality, fssai_no, dish_title, description, diet_type, price_inr, portions_left, cutoff_time),
            )
            conn.commit()
            flash(f"Published '{dish_title}' for {chef_name}.", "success")

    cur.execute("SELECT * FROM menus ORDER BY id DESC;")
    menus = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("chef.html", menus=menus)


if __name__ == "__main__":
    with app.app_context():
        init_db()
    app.run(host="0.0.0.0", port=5000)
