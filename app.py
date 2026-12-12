import os
from datetime import date, datetime
from functools import wraps
import sqlite3

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.security import check_password_hash

from database import get_db_connection, init_db

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "digital-inventory-secret-key-change-in-production")

# Ensure database and sample data exist on startup
init_db()


def login_required(view_func):
    """Redirect unauthenticated users to the admin login page."""

    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access the shop dashboard.", "warning")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)

    return wrapped_view


@app.context_processor
def inject_low_stock_count():
    """Make low-stock alert count available in the sidebar on all pages."""
    if "user_id" not in session:
        return {"nav_low_stock_count": 0}
    conn = get_db_connection()
    count = conn.execute(
        "SELECT COUNT(*) FROM products WHERE stock_quantity <= low_stock_threshold"
    ).fetchone()[0]
    conn.close()
    return {"nav_low_stock_count": count}


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Username and password are required.", "danger")
            return render_template("login.html")

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["full_name"] = user["full_name"]
            flash(f"Welcome back, {user['full_name']}!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/")
@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db_connection()

    total_products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    total_stock = conn.execute(
        "SELECT COALESCE(SUM(stock_quantity), 0) FROM products"
    ).fetchone()[0]
    total_revenue = conn.execute(
        "SELECT COALESCE(SUM(total_amount), 0.0) FROM sales"
    ).fetchone()[0]

    today_str = date.today().isoformat()
    today_revenue = conn.execute(
        "SELECT COALESCE(SUM(total_amount), 0.0) FROM sales WHERE DATE(created_at) = ?",
        (today_str,),
    ).fetchone()[0]

    low_stock_items = conn.execute(
        """
        SELECT * FROM products
        WHERE stock_quantity <= low_stock_threshold
        ORDER BY stock_quantity ASC, name ASC
        """
    ).fetchall()

    recent_sales = conn.execute(
        """
        SELECT * FROM sales
        ORDER BY created_at DESC, id DESC
        LIMIT 5
        """
    ).fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        total_products=total_products,
        total_stock=total_stock,
        total_revenue=total_revenue,
        today_revenue=today_revenue,
        low_stock_items=low_stock_items,
        recent_sales=recent_sales,
    )


@app.route("/products")
@login_required
def products():
    search_query = request.args.get("q", "").strip()
    conn = get_db_connection()

    if search_query:
        like_term = f"%{search_query}%"
        product_list = conn.execute(
            """
            SELECT * FROM products
            WHERE product_code LIKE ? OR name LIKE ?
            ORDER BY id DESC
            """,
            (like_term, like_term),
        ).fetchall()
    else:
        product_list = conn.execute(
            "SELECT * FROM products ORDER BY id DESC"
        ).fetchall()

    conn.close()
    return render_template(
        "products.html", products=product_list, search_query=search_query
    )


@app.route("/products/add", methods=["POST"])
@login_required
def add_product():
    product_code = request.form.get("product_code", "").strip().upper()
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "Stationery").strip() or "Stationery"
    price_raw = request.form.get("price", "").strip()
    stock_raw = request.form.get("stock_quantity", "").strip()
    threshold_raw = request.form.get("low_stock_threshold", "10").strip()

    if not product_code or not name:
        flash("Product ID and Product Name are required.", "danger")
        return redirect(url_for("products"))

    try:
        price = float(price_raw)
        stock_quantity = int(stock_raw)
        low_stock_threshold = int(threshold_raw) if threshold_raw else 10
        if price < 0 or stock_quantity < 0 or low_stock_threshold < 0:
            raise ValueError("Negative values are not allowed.")
    except ValueError:
        flash("Price must be a valid non-negative number and stock must be a whole number.", "danger")
        return redirect(url_for("products"))

    conn = get_db_connection()
    try:
        conn.execute(
            """
            INSERT INTO products (product_code, name, category, price, stock_quantity, low_stock_threshold)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (product_code, name, category, price, stock_quantity, low_stock_threshold),
        )
        conn.commit()
        flash(f"Product '{name}' ({product_code}) added successfully.", "success")
    except sqlite3.IntegrityError:
        flash(f"Product ID '{product_code}' already exists. Please use a unique ID.", "danger")
    finally:
        conn.close()

    return redirect(url_for("products"))


@app.route("/products/edit/<int:product_id>", methods=["POST"])
@login_required
def edit_product(product_id):
    product_code = request.form.get("product_code", "").strip().upper()
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "Stationery").strip() or "Stationery"
    price_raw = request.form.get("price", "").strip()
    stock_raw = request.form.get("stock_quantity", "").strip()
    threshold_raw = request.form.get("low_stock_threshold", "10").strip()

    if not product_code or not name:
        flash("Product ID and Product Name are required.", "danger")
        return redirect(url_for("products"))

    try:
        price = float(price_raw)
        stock_quantity = int(stock_raw)
        low_stock_threshold = int(threshold_raw) if threshold_raw else 10
        if price < 0 or stock_quantity < 0 or low_stock_threshold < 0:
            raise ValueError("Negative values are not allowed.")
    except ValueError:
        flash("Price must be a valid non-negative number and stock must be a whole number.", "danger")
        return redirect(url_for("products"))

    conn = get_db_connection()
    try:
        conn.execute(
            """
            UPDATE products
            SET product_code = ?, name = ?, category = ?, price = ?,
                stock_quantity = ?, low_stock_threshold = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (product_code, name, category, price, stock_quantity, low_stock_threshold, product_id),
        )
        conn.commit()
        flash(f"Product '{name}' updated successfully.", "success")
    except sqlite3.IntegrityError:
        flash(f"Product ID '{product_code}' is already used by another product.", "danger")
    finally:
        conn.close()

    return redirect(url_for("products"))


@app.route("/products/delete/<int:product_id>", methods=["POST"])
@login_required
def delete_product(product_id):
    conn = get_db_connection()
    try:
        product = conn.execute(
            "SELECT name FROM products WHERE id = ?", (product_id,)
        ).fetchone()
        if not product:
            flash("Product not found.", "warning")
            return redirect(url_for("products"))

        conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
        conn.commit()
        flash(f"Product '{product['name']}' deleted.", "success")
    except sqlite3.IntegrityError:
        flash(
            "Cannot delete this product because it has existing sales records. You can set its stock to 0 instead.",
            "warning",
        )
    finally:
        conn.close()

    return redirect(url_for("products"))


@app.route("/sales")
@login_required
def sales():
    conn = get_db_connection()
    product_list = conn.execute(
        "SELECT * FROM products ORDER BY name ASC"
    ).fetchall()
    conn.close()
    return render_template("sales.html", products=product_list)


@app.route("/api/sales", methods=["POST"])
@login_required
def create_sale():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid request payload."}), 400

    customer_name = (data.get("customer_name") or "Walk-in Customer").strip()
    if not customer_name:
        customer_name = "Walk-in Customer"

    items = data.get("items", [])
    if not items or not isinstance(items, list):
        return jsonify({"error": "Please add at least one product to the bill."}), 400

    conn = get_db_connection()
    try:
        validated_items = []
        total_amount = 0.0

        for item in items:
            product_id = item.get("product_id")
            quantity = item.get("quantity")

            if not isinstance(product_id, int) or not isinstance(quantity, int) or quantity <= 0:
                return jsonify({"error": "Invalid product or quantity in cart."}), 400

            product = conn.execute(
                "SELECT * FROM products WHERE id = ?", (product_id,)
            ).fetchone()

            if not product:
                return jsonify({"error": f"Product ID {product_id} not found."}), 404

            if product["stock_quantity"] < quantity:
                return (
                    jsonify(
                        {
                            "error": f"Insufficient stock for '{product['name']}'. Available: {product['stock_quantity']}, Requested: {quantity}."
                        }
                    ),
                    400,
                )

            subtotal = round(product["price"] * quantity, 2)
            total_amount = round(total_amount + subtotal, 2)

            validated_items.append(
                {
                    "product_id": product["id"],
                    "product_code": product["product_code"],
                    "product_name": product["name"],
                    "quantity": quantity,
                    "unit_price": product["price"],
                    "subtotal": subtotal,
                }
            )

        # Generate unique bill number: BILL-YYYYMMDD-XXXX
        today_compact = datetime.now().strftime("%Y%m%d")
        count_today = conn.execute(
            "SELECT COUNT(*) FROM sales WHERE bill_number LIKE ?",
            (f"BILL-{today_compact}-%",),
        ).fetchone()[0]
        bill_number = f"BILL-{today_compact}-{count_today + 1:04d}"

        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO sales (bill_number, customer_name, total_amount)
            VALUES (?, ?, ?)
            """,
            (bill_number, customer_name, total_amount),
        )
        sale_id = cursor.lastrowid

        for v_item in validated_items:
            cursor.execute(
                """
                INSERT INTO sale_items (sale_id, product_id, product_code, product_name, quantity, unit_price, subtotal)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sale_id,
                    v_item["product_id"],
                    v_item["product_code"],
                    v_item["product_name"],
                    v_item["quantity"],
                    v_item["unit_price"],
                    v_item["subtotal"],
                ),
            )
            # Automatically deduct stock
            cursor.execute(
                """
                UPDATE products
                SET stock_quantity = stock_quantity - ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (v_item["quantity"], v_item["product_id"]),
            )

        conn.commit()

        sale_row = conn.execute(
            "SELECT * FROM sales WHERE id = ?", (sale_id,)
        ).fetchone()

        return jsonify(
            {
                "message": "Sale completed and bill generated!",
                "bill": {
                    "id": sale_row["id"],
                    "bill_number": sale_row["bill_number"],
                    "customer_name": sale_row["customer_name"],
                    "total_amount": sale_row["total_amount"],
                    "created_at": sale_row["created_at"],
                    "items": validated_items,
                },
            }
        ), 201

    except Exception as exc:
        conn.rollback()
        return jsonify({"error": f"Failed to process sale: {str(exc)}"}), 500
    finally:
        conn.close()


@app.route("/api/sales/<int:sale_id>")
@login_required
def get_sale_details(sale_id):
    conn = get_db_connection()
    sale = conn.execute("SELECT * FROM sales WHERE id = ?", (sale_id,)).fetchone()
    if not sale:
        conn.close()
        return jsonify({"error": "Sale record not found."}), 404

    items = conn.execute(
        "SELECT * FROM sale_items WHERE sale_id = ?", (sale_id,)
    ).fetchall()
    conn.close()

    return jsonify(
        {
            "id": sale["id"],
            "bill_number": sale["bill_number"],
            "customer_name": sale["customer_name"],
            "total_amount": sale["total_amount"],
            "created_at": sale["created_at"],
            "items": [dict(item) for item in items],
        }
    )


@app.route("/reports")
@login_required
def reports():
    selected_date = request.args.get("date", date.today().isoformat()).strip()
    show_all = request.args.get("all", "") == "1"

    conn = get_db_connection()

    if show_all:
        sales_list = conn.execute(
            "SELECT * FROM sales ORDER BY created_at DESC, id DESC"
        ).fetchall()
        summary = conn.execute(
            """
            SELECT COUNT(*) AS bill_count,
                   COALESCE(SUM(total_amount), 0.0) AS total_revenue
            FROM sales
            """
        ).fetchone()
    else:
        sales_list = conn.execute(
            """
            SELECT * FROM sales
            WHERE DATE(created_at) = ?
            ORDER BY created_at DESC, id DESC
            """,
            (selected_date,),
        ).fetchall()
        summary = conn.execute(
            """
            SELECT COUNT(*) AS bill_count,
                   COALESCE(SUM(total_amount), 0.0) AS total_revenue
            FROM sales
            WHERE DATE(created_at) = ?
            """,
            (selected_date,),
        ).fetchone()

    conn.close()

    return render_template(
        "reports.html",
        sales=sales_list,
        summary=summary,
        selected_date=selected_date,
        show_all=show_all,
    )


@app.route("/manifest.json")
def manifest():
    """Serve the web app manifest with the standard manifest MIME type."""
    return send_from_directory("static", "manifest.json", mimetype="application/manifest+json")


@app.route("/sw.js")
def service_worker():
    """Serve the service worker from root so its scope covers the entire app."""
    return send_from_directory("static", "sw.js", mimetype="application/javascript")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
