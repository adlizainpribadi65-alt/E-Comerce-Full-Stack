"""
A'dosy Shop - Python HTTP Server (stdlib only)
Endpoints:
  POST /api/auth/register
  POST /api/auth/login
  POST /api/auth/logout
  GET  /api/auth/me
  PUT  /api/auth/profile
  GET  /api/products          ?category=&search=&sort=
  GET  /api/products/<id>
  POST /api/products           (admin)
  PUT  /api/products/<id>      (admin)
  DELETE /api/products/<id>   (admin)
  GET  /api/cart
  POST /api/cart
  PUT  /api/cart/<id>
  DELETE /api/cart/<id>
  POST /api/checkout
  GET  /api/orders             (mine, or all if admin)
  GET  /api/orders/<id>
  GET  /api/orders/track       ?code=
  PUT  /api/orders/<id>/status (admin)
  GET  /api/admin/stats        (admin)
  GET  /api/admin/users        (admin)
  GET  /api/admin/sales        (admin)
  POST /api/promo/validate
  GET  /static/*               (serve static files)
  GET  /*                      (serve index.html SPA)
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
import json
import os
import mimetypes
import secrets
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from db import get_connection, hash_password, verify_password, init_db

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
import os
PORT = int(os.environ.get("PORT", 7891))

PROMO_CODES = {
    "ADOSY10": {"type": "percent", "value": 10, "label": "Diskon 10% Spesial A'dosy"},
    "ADOSY50K": {"type": "fixed", "value": 50000, "label": "Potongan Rp 50.000"},
    "NEWUSER20": {"type": "percent", "value": 20, "label": "Diskon 20% Pengguna Baru"},
    "GRATIS ONGKIR": {"type": "shipping", "value": 0, "label": "Gratis Ongkos Kirim"},
    "KEKINIAN10": {"type": "percent", "value": 10, "label": "Diskon 10%"},
}


def get_session_user(handler):
    cookie_header = handler.headers.get("Cookie", "")
    token = None
    for part in cookie_header.split(";"):
        part = part.strip()
        if part.startswith("session="):
            token = part[8:]
    if not token:
        auth = handler.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            token = auth[7:]
    if not token:
        return None
    conn = get_connection()
    row = conn.execute(
        "SELECT u.* FROM sessions s JOIN users u ON s.user_id = u.id WHERE s.token = ?",
        (token,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def read_body(handler):
    length = int(handler.headers.get("Content-Length", 0))
    if length == 0:
        return {}
    raw = handler.rfile.read(length)
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return {}


def send_json(handler, data, status=200, headers=None):
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Access-Control-Allow-Origin", "*")
    if headers:
        for k, v in headers.items():
            handler.send_header(k, v)
    handler.end_headers()
    handler.wfile.write(body)


def send_error(handler, msg, status=400):
    send_json(handler, {"success": False, "message": msg}, status)


# ───────────────────────────── ROUTE HANDLERS ──────────────────────────────

def handle_register(handler):
    data = read_body(handler)
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not name or not email or not password:
        return send_error(handler, "Nama, email, dan password wajib diisi.")
    if len(password) < 6:
        return send_error(handler, "Password minimal 6 karakter.")
    conn = get_connection()
    if conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone():
        conn.close()
        return send_error(handler, "Email sudah terdaftar.")
    pw_hash = hash_password(password)
    now = datetime.now().isoformat()
    conn.execute(
        "INSERT INTO users (name, email, password_hash, role, phone, address, created_at) VALUES (?, ?, ?, 'customer', '', '', ?)",
        (name, email, pw_hash, now),
    )
    conn.commit()
    user_id = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()[0]
    token = secrets.token_hex(32)
    conn.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)", (token, user_id, now))
    conn.commit()
    conn.close()
    send_json(handler, {"success": True, "token": token, "user": {"id": user_id, "name": name, "email": email, "role": "customer"}},
              headers={"Set-Cookie": f"session={token}; Path=/; HttpOnly; SameSite=Lax"})


def handle_login(handler):
    data = read_body(handler)
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if not row or not verify_password(password, row["password_hash"]):
        conn.close()
        return send_error(handler, "Email atau password salah.")
    token = secrets.token_hex(32)
    conn.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)", (token, row["id"], datetime.now().isoformat()))
    conn.commit()
    conn.close()
    send_json(handler, {"success": True, "token": token, "user": {"id": row["id"], "name": row["name"], "email": row["email"], "role": row["role"]}},
              headers={"Set-Cookie": f"session={token}; Path=/; HttpOnly; SameSite=Lax"})


def handle_logout(handler, user):
    if not user:
        return send_json(handler, {"success": True})
    cookie_header = handler.headers.get("Cookie", "")
    for part in cookie_header.split(";"):
        part = part.strip()
        if part.startswith("session="):
            token = part[8:]
            conn = get_connection()
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
            conn.close()
            break
    send_json(handler, {"success": True}, headers={"Set-Cookie": "session=; Path=/; Max-Age=0"})


def handle_me(handler, user):
    if not user:
        return send_error(handler, "Belum login.", 401)
    send_json(handler, {"success": True, "user": {k: v for k, v in user.items() if k != "password_hash"}})


def handle_update_profile(handler, user):
    if not user:
        return send_error(handler, "Belum login.", 401)
    data = read_body(handler)
    name = (data.get("name") or "").strip()
    phone = (data.get("phone") or "").strip()
    address = (data.get("address") or "").strip()
    if not name:
        return send_error(handler, "Nama tidak boleh kosong.")
    conn = get_connection()
    conn.execute("UPDATE users SET name=?, phone=?, address=? WHERE id=?", (name, phone, address, user["id"]))
    conn.commit()
    updated = conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone()
    conn.close()
    u = {k: v for k, v in dict(updated).items() if k != "password_hash"}
    send_json(handler, {"success": True, "user": u, "message": "Profil berhasil diperbarui."})


# ────────────── PRODUCTS ──────────────

def handle_get_products(handler, params):
    category = (params.get("category") or [""])[0]
    search = (params.get("search") or [""])[0].lower()
    sort = (params.get("sort") or ["newest"])[0]
    conn = get_connection()
    sql = "SELECT * FROM products WHERE 1=1"
    args = []
    if category and category != "Semua":
        sql += " AND category = ?"
        args.append(category)
    if search:
        sql += " AND (LOWER(name) LIKE ? OR LOWER(category) LIKE ?)"
        args += [f"%{search}%", f"%{search}%"]
    sort_map = {
        "newest": "id DESC",
        "price_asc": "price ASC",
        "price_desc": "price DESC",
        "rating": "rating DESC",
        "popular": "sold_count DESC",
    }
    sql += f" ORDER BY {sort_map.get(sort, 'id DESC')}"
    rows = conn.execute(sql, args).fetchall()
    conn.close()
    send_json(handler, {"success": True, "products": [dict(r) for r in rows]})


def handle_get_product(handler, pid):
    conn = get_connection()
    row = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    conn.close()
    if not row:
        return send_error(handler, "Produk tidak ditemukan.", 404)
    send_json(handler, {"success": True, "product": dict(row)})


def handle_create_product(handler, user):
    if not user or user["role"] != "admin":
        return send_error(handler, "Akses ditolak.", 403)
    data = read_body(handler)
    required = ["sku", "name", "category", "price", "original_price", "stock", "image_url", "description"]
    for f in required:
        if not data.get(f):
            return send_error(handler, f"Field '{f}' wajib diisi.")
    conn = get_connection()
    now = datetime.now().isoformat()
    conn.execute(
        """INSERT INTO products (sku, name, category, price, original_price, stock, rating, reviews_count, sold_count, badge, image_url, description, variants, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (data["sku"], data["name"], data["category"], int(data["price"]), int(data["original_price"]),
         int(data["stock"]), float(data.get("rating", 4.5)), int(data.get("reviews_count", 0)),
         int(data.get("sold_count", 0)), data.get("badge", ""),
         data["image_url"], data["description"], json.dumps(data.get("variants", ["Default"])), now),
    )
    conn.commit()
    pid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    row = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    conn.close()
    send_json(handler, {"success": True, "product": dict(row)}, 201)


def handle_update_product(handler, pid, user):
    if not user or user["role"] != "admin":
        return send_error(handler, "Akses ditolak.", 403)
    data = read_body(handler)
    conn = get_connection()
    row = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    if not row:
        conn.close()
        return send_error(handler, "Produk tidak ditemukan.", 404)
    fields = {
        "name": data.get("name", row["name"]),
        "category": data.get("category", row["category"]),
        "price": int(data.get("price", row["price"])),
        "original_price": int(data.get("original_price", row["original_price"])),
        "stock": int(data.get("stock", row["stock"])),
        "badge": data.get("badge", row["badge"]),
        "image_url": data.get("image_url", row["image_url"]),
        "description": data.get("description", row["description"]),
        "variants": json.dumps(data["variants"]) if "variants" in data else row["variants"],
    }
    conn.execute(
        """UPDATE products SET name=?, category=?, price=?, original_price=?, stock=?, badge=?, image_url=?, description=?, variants=? WHERE id=?""",
        (*fields.values(), pid),
    )
    conn.commit()
    updated = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    conn.close()
    send_json(handler, {"success": True, "product": dict(updated)})


def handle_delete_product(handler, pid, user):
    if not user or user["role"] != "admin":
        return send_error(handler, "Akses ditolak.", 403)
    conn = get_connection()
    conn.execute("DELETE FROM products WHERE id = ?", (pid,))
    conn.commit()
    conn.close()
    send_json(handler, {"success": True, "message": "Produk dihapus."})


# ────────────── CART ──────────────

def handle_get_cart(handler, user):
    if not user:
        return send_error(handler, "Belum login.", 401)
    conn = get_connection()
    rows = conn.execute(
        """SELECT ci.id, ci.product_id, ci.variant, ci.quantity,
           p.name, p.price, p.original_price, p.image_url, p.stock, p.category
           FROM cart_items ci JOIN products p ON ci.product_id = p.id
           WHERE ci.user_id = ?""",
        (user["id"],),
    ).fetchall()
    conn.close()
    send_json(handler, {"success": True, "cart": [dict(r) for r in rows]})


def handle_add_cart(handler, user):
    if not user:
        return send_error(handler, "Belum login.", 401)
    data = read_body(handler)
    pid = data.get("product_id")
    variant = data.get("variant", "Default")
    qty = int(data.get("quantity", 1))
    conn = get_connection()
    p = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    if not p:
        conn.close()
        return send_error(handler, "Produk tidak ditemukan.", 404)
    existing = conn.execute("SELECT * FROM cart_items WHERE user_id=? AND product_id=? AND variant=?", (user["id"], pid, variant)).fetchone()
    if existing:
        new_qty = existing["quantity"] + qty
        conn.execute("UPDATE cart_items SET quantity=? WHERE id=?", (new_qty, existing["id"]))
    else:
        conn.execute("INSERT INTO cart_items (user_id, product_id, variant, quantity) VALUES (?, ?, ?, ?)", (user["id"], pid, variant, qty))
    conn.commit()
    rows = conn.execute(
        """SELECT ci.id, ci.product_id, ci.variant, ci.quantity, p.name, p.price, p.original_price, p.image_url, p.stock, p.category
           FROM cart_items ci JOIN products p ON ci.product_id = p.id WHERE ci.user_id = ?""",
        (user["id"],),
    ).fetchall()
    conn.close()
    send_json(handler, {"success": True, "cart": [dict(r) for r in rows]})


def handle_update_cart(handler, cid, user):
    if not user:
        return send_error(handler, "Belum login.", 401)
    data = read_body(handler)
    qty = int(data.get("quantity", 1))
    conn = get_connection()
    if qty <= 0:
        conn.execute("DELETE FROM cart_items WHERE id=? AND user_id=?", (cid, user["id"]))
    else:
        conn.execute("UPDATE cart_items SET quantity=? WHERE id=? AND user_id=?", (qty, cid, user["id"]))
    conn.commit()
    rows = conn.execute(
        """SELECT ci.id, ci.product_id, ci.variant, ci.quantity, p.name, p.price, p.original_price, p.image_url, p.stock, p.category
           FROM cart_items ci JOIN products p ON ci.product_id = p.id WHERE ci.user_id = ?""",
        (user["id"],),
    ).fetchall()
    conn.close()
    send_json(handler, {"success": True, "cart": [dict(r) for r in rows]})


def handle_delete_cart(handler, cid, user):
    if not user:
        return send_error(handler, "Belum login.", 401)
    conn = get_connection()
    conn.execute("DELETE FROM cart_items WHERE id=? AND user_id=?", (cid, user["id"]))
    conn.commit()
    rows = conn.execute(
        """SELECT ci.id, ci.product_id, ci.variant, ci.quantity, p.name, p.price, p.original_price, p.image_url, p.stock, p.category
           FROM cart_items ci JOIN products p ON ci.product_id = p.id WHERE ci.user_id = ?""",
        (user["id"],),
    ).fetchall()
    conn.close()
    send_json(handler, {"success": True, "cart": [dict(r) for r in rows]})


# ────────────── CHECKOUT ──────────────

def handle_checkout(handler, user):
    if not user:
        return send_error(handler, "Belum login.", 401)
    data = read_body(handler)
    conn = get_connection()
    cart = conn.execute(
        """SELECT ci.*, p.name, p.price, p.image_url, p.category, p.stock FROM cart_items ci
           JOIN products p ON ci.product_id = p.id WHERE ci.user_id = ?""",
        (user["id"],),
    ).fetchall()
    if not cart:
        conn.close()
        return send_error(handler, "Keranjang belanja kosong.")

    subtotal = sum(r["price"] * r["quantity"] for r in cart)
    shipping_cost = int(data.get("shipping_cost", 15000))
    promo_code = (data.get("promo_code") or "").strip().upper()
    discount = 0
    if promo_code and promo_code in PROMO_CODES:
        p = PROMO_CODES[promo_code]
        if p["type"] == "percent":
            discount = int(subtotal * p["value"] / 100)
        elif p["type"] == "fixed":
            discount = min(p["value"], subtotal)
        elif p["type"] == "shipping":
            discount = shipping_cost
            shipping_cost = 0
    total = subtotal + shipping_cost - discount

    now = datetime.now()
    code = f"ADS-{now.strftime('%Y%m%d%H%M%S')}-{user['id']:03d}"
    conn.execute(
        """INSERT INTO orders (order_code, user_id, customer_name, customer_phone, shipping_address, shipping_method, shipping_cost, payment_method, promo_code, discount_amount, subtotal, total_amount, status, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Diproses', ?)""",
        (code, user["id"], data.get("customer_name", user["name"]), data.get("customer_phone", ""),
         data.get("shipping_address", ""), data.get("shipping_method", "Reguler"),
         shipping_cost, data.get("payment_method", "QRIS Instant"),
         promo_code, discount, subtotal, total, now.isoformat()),
    )
    oid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    for item in cart:
        conn.execute(
            """INSERT INTO order_items (order_id, product_id, product_name, product_image, category, variant, price, quantity)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (oid, item["product_id"], item["name"], item["image_url"], item["category"], item["variant"], item["price"], item["quantity"]),
        )
        new_stock = max(0, item["stock"] - item["quantity"])
        conn.execute("UPDATE products SET stock=?, sold_count=sold_count+? WHERE id=?", (new_stock, item["quantity"], item["product_id"]))
    conn.execute("DELETE FROM cart_items WHERE user_id=?", (user["id"],))
    conn.commit()

    order_row = conn.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    items_rows = conn.execute("SELECT * FROM order_items WHERE order_id=?", (oid,)).fetchall()
    conn.close()
    order_data = dict(order_row)
    order_data["items"] = [dict(r) for r in items_rows]
    send_json(handler, {"success": True, "order": order_data}, 201)


# ────────────── ORDERS ──────────────

def handle_get_orders(handler, user):
    if not user:
        return send_error(handler, "Belum login.", 401)
    conn = get_connection()
    if user["role"] == "admin":
        rows = conn.execute("SELECT o.*, u.name as user_name, u.email as user_email FROM orders o JOIN users u ON o.user_id = u.id ORDER BY o.created_at DESC").fetchall()
    else:
        rows = conn.execute("SELECT * FROM orders WHERE user_id=? ORDER BY created_at DESC", (user["id"],)).fetchall()
    orders = []
    for r in rows:
        o = dict(r)
        items = conn.execute("SELECT * FROM order_items WHERE order_id=?", (o["id"],)).fetchall()
        o["items"] = [dict(i) for i in items]
        orders.append(o)
    conn.close()
    send_json(handler, {"success": True, "orders": orders})


def handle_get_order(handler, oid, user):
    if not user:
        return send_error(handler, "Belum login.", 401)
    conn = get_connection()
    if user["role"] == "admin":
        row = conn.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    else:
        row = conn.execute("SELECT * FROM orders WHERE id=? AND user_id=?", (oid, user["id"])).fetchone()
    if not row:
        conn.close()
        return send_error(handler, "Pesanan tidak ditemukan.", 404)
    o = dict(row)
    items = conn.execute("SELECT * FROM order_items WHERE order_id=?", (oid,)).fetchall()
    o["items"] = [dict(i) for i in items]
    conn.close()
    send_json(handler, {"success": True, "order": o})


def handle_update_order_status(handler, oid, user):
    if not user or user["role"] != "admin":
        return send_error(handler, "Akses ditolak.", 403)
    data = read_body(handler)
    status = data.get("status")
    valid = ["Diproses", "Dikemas", "Dikirim", "Selesai", "Dibatalkan"]
    if status not in valid:
        return send_error(handler, f"Status tidak valid. Pilihan: {', '.join(valid)}")
    conn = get_connection()
    conn.execute("UPDATE orders SET status=? WHERE id=?", (status, oid))
    conn.commit()
    conn.close()
    send_json(handler, {"success": True, "message": f"Status diperbarui ke '{status}'."})


def handle_track_order(handler, params):
    code = (params.get("code") or [""])[0].strip()
    if not code:
        return send_error(handler, "Kode pesanan wajib diisi.")
    conn = get_connection()
    row = conn.execute("SELECT * FROM orders WHERE LOWER(order_code) = LOWER(?)", (code,)).fetchone()
    if not row:
        conn.close()
        return send_error(handler, "Pesanan tidak ditemukan. Periksa kembali kode pesanan Anda.", 404)
    o = dict(row)
    items = conn.execute("SELECT product_name, category, variant, price, quantity FROM order_items WHERE order_id=?", (o["id"],)).fetchall()
    conn.close()
    phone = o.get("customer_phone", "")
    masked_phone = phone[:4] + "****" + phone[-2:] if len(phone) >= 6 else phone
    o["customer_phone"] = masked_phone
    o["items"] = [dict(i) for i in items]
    send_json(handler, {"success": True, "order": o})


# ────────────── ADMIN ──────────────

def handle_admin_stats(handler, user):
    if not user or user["role"] != "admin":
        return send_error(handler, "Akses ditolak.", 403)
    conn = get_connection()
    total_revenue = conn.execute("SELECT COALESCE(SUM(total_amount),0) FROM orders WHERE status != 'Dibatalkan'").fetchone()[0]
    total_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    total_customers = conn.execute("SELECT COUNT(*) FROM users WHERE role='customer'").fetchone()[0]
    total_products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    low_stock = conn.execute("SELECT COUNT(*) FROM products WHERE stock <= 5 AND stock > 0").fetchone()[0]
    out_of_stock = conn.execute("SELECT COUNT(*) FROM products WHERE stock = 0").fetchone()[0]
    status_counts = conn.execute(
        "SELECT status, COUNT(*) as cnt FROM orders GROUP BY status"
    ).fetchall()
    recent_orders = conn.execute(
        "SELECT o.*, u.name as user_name FROM orders o JOIN users u ON o.user_id = u.id ORDER BY o.created_at DESC LIMIT 8"
    ).fetchall()
    top_products = conn.execute(
        "SELECT id, name, sold_count, price, image_url, stock FROM products ORDER BY sold_count DESC LIMIT 6"
    ).fetchall()
    conn.close()
    send_json(handler, {
        "success": True,
        "stats": {
            "total_revenue": total_revenue,
            "total_orders": total_orders,
            "total_customers": total_customers,
            "total_products": total_products,
            "low_stock_count": low_stock,
            "out_of_stock_count": out_of_stock,
            "order_status_counts": {r["status"]: r["cnt"] for r in status_counts},
            "recent_orders": [dict(r) for r in recent_orders],
            "top_products": [dict(r) for r in top_products],
        },
    })


def handle_admin_users(handler, user):
    if not user or user["role"] != "admin":
        return send_error(handler, "Akses ditolak.", 403)
    conn = get_connection()
    rows = conn.execute(
        """SELECT u.*, COUNT(o.id) as order_count, COALESCE(SUM(o.total_amount),0) as total_spent
           FROM users u LEFT JOIN orders o ON u.id = o.user_id
           GROUP BY u.id ORDER BY u.created_at DESC"""
    ).fetchall()
    conn.close()
    users = [{k: v for k, v in dict(r).items() if k != "password_hash"} for r in rows]
    send_json(handler, {"success": True, "users": users})


def handle_admin_sales(handler, user):
    if not user or user["role"] != "admin":
        return send_error(handler, "Akses ditolak.", 403)
    conn = get_connection()
    daily_sales = conn.execute(
        """SELECT substr(created_at,1,10) as date,
           COUNT(*) as orders, SUM(total_amount) as revenue, SUM(discount_amount) as discounts
           FROM orders WHERE status != 'Dibatalkan'
           GROUP BY substr(created_at,1,10) ORDER BY date DESC LIMIT 30"""
    ).fetchall()
    category_sales = conn.execute(
        """SELECT oi.category, SUM(oi.price * oi.quantity) as revenue, SUM(oi.quantity) as units
           FROM order_items oi
           JOIN orders o ON oi.order_id = o.id
           WHERE o.status != 'Dibatalkan'
           GROUP BY oi.category ORDER BY revenue DESC"""
    ).fetchall()
    top_products = conn.execute(
        """SELECT oi.product_name, oi.product_image, oi.category,
           SUM(oi.price * oi.quantity) as revenue, SUM(oi.quantity) as units
           FROM order_items oi
           JOIN orders o ON oi.order_id = o.id
           WHERE o.status != 'Dibatalkan'
           GROUP BY oi.product_id ORDER BY revenue DESC LIMIT 10"""
    ).fetchall()
    conn.close()
    send_json(handler, {
        "success": True,
        "daily_sales": [dict(r) for r in daily_sales],
        "category_sales": [dict(r) for r in category_sales],
        "top_products": [dict(r) for r in top_products],
    })


# ────────────── PROMO ──────────────

def handle_promo_validate(handler):
    data = read_body(handler)
    code = (data.get("code") or "").strip().upper()
    subtotal = int(data.get("subtotal", 0))
    shipping_cost = int(data.get("shipping_cost", 15000))
    if code not in PROMO_CODES:
        return send_error(handler, "Kode promo tidak valid.")
    p = PROMO_CODES[code]
    if p["type"] == "percent":
        discount = int(subtotal * p["value"] / 100)
    elif p["type"] == "fixed":
        discount = min(p["value"], subtotal)
    elif p["type"] == "shipping":
        discount = shipping_cost
    else:
        discount = 0
    send_json(handler, {"success": True, "promo": {**p, "code": code}, "discount": discount})


# ────────────── STATIC FILES ──────────────

def serve_static(handler, path):
    file_path = os.path.join(STATIC_DIR, path.lstrip("/"))
    if os.path.isdir(file_path):
        file_path = os.path.join(file_path, "index.html")
    if not os.path.exists(file_path):
        # SPA fallback
        file_path = os.path.join(STATIC_DIR, "index.html")
    if not os.path.exists(file_path):
        handler.send_response(404)
        handler.end_headers()
        return
    mime, _ = mimetypes.guess_type(file_path)
    with open(file_path, "rb") as f:
        data = f.read()
    handler.send_response(200)
    handler.send_header("Content-Type", mime or "application/octet-stream")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


# ────────────── MAIN REQUEST HANDLER ──────────────

class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # silence default logs

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def _route(self, method):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        params = parse_qs(parsed.query)
        user = get_session_user(self)

        # ── AUTH ──
        if path == "/api/auth/register" and method == "POST":
            return handle_register(self)
        if path == "/api/auth/login" and method == "POST":
            return handle_login(self)
        if path == "/api/auth/logout" and method == "POST":
            return handle_logout(self, user)
        if path == "/api/auth/me" and method == "GET":
            return handle_me(self, user)
        if path == "/api/auth/profile" and method == "PUT":
            return handle_update_profile(self, user)

        # ── PRODUCTS ──
        if path == "/api/products" and method == "GET":
            return handle_get_products(self, params)
        if path == "/api/products" and method == "POST":
            return handle_create_product(self, user)
        m = path.startswith("/api/products/")
        if m:
            try:
                pid = int(path.split("/")[-1])
            except ValueError:
                return send_error(self, "ID tidak valid.", 400)
            if method == "GET":
                return handle_get_product(self, pid)
            if method == "PUT":
                return handle_update_product(self, pid, user)
            if method == "DELETE":
                return handle_delete_product(self, pid, user)

        # ── CART ──
        if path == "/api/cart" and method == "GET":
            return handle_get_cart(self, user)
        if path == "/api/cart" and method == "POST":
            return handle_add_cart(self, user)
        if path.startswith("/api/cart/"):
            try:
                cid = int(path.split("/")[-1])
            except ValueError:
                return send_error(self, "ID tidak valid.", 400)
            if method == "PUT":
                return handle_update_cart(self, cid, user)
            if method == "DELETE":
                return handle_delete_cart(self, cid, user)

        # ── CHECKOUT ──
        if path == "/api/checkout" and method == "POST":
            return handle_checkout(self, user)

        # ── ORDERS ──
        if path == "/api/orders/track" and method == "GET":
            return handle_track_order(self, params)
        if path == "/api/orders" and method == "GET":
            return handle_get_orders(self, user)
        if path.startswith("/api/orders/"):
            parts = path.split("/")
            try:
                oid = int(parts[3])
            except (IndexError, ValueError):
                return send_error(self, "ID tidak valid.", 400)
            if len(parts) == 5 and parts[4] == "status" and method == "PUT":
                return handle_update_order_status(self, oid, user)
            if method == "GET":
                return handle_get_order(self, oid, user)

        # ── ADMIN ──
        if path == "/api/admin/stats" and method == "GET":
            return handle_admin_stats(self, user)
        if path == "/api/admin/users" and method == "GET":
            return handle_admin_users(self, user)
        if path == "/api/admin/sales" and method == "GET":
            return handle_admin_sales(self, user)

        # ── PROMO ──
        if path == "/api/promo/validate" and method == "POST":
            return handle_promo_validate(self)

        # ── STATIC ──
        return serve_static(self, parsed.path)

    def do_GET(self):
        self._route("GET")

    def do_POST(self):
        self._route("POST")

    def do_PUT(self):
        self._route("PUT")

    def do_DELETE(self):
        self._route("DELETE")


if __name__ == "__main__":
    init_db()
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"🚀 A'dosy Shop berjalan di http://0.0.0.0:{PORT}")
    print(f"   Admin login : admin@adosyshop.com / admin123")
    print(f"   User login  : raka@gmail.com / user123")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
