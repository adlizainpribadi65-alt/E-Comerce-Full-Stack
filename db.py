import sqlite3
import hashlib
import secrets
import os
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ecommerce.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(password: str, salt: str = None) -> str:
    if salt is None:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, hex_hash = stored_hash.split("$", 1)
        return secrets.compare_digest(hash_password(password, salt), stored_hash)
    except Exception:
        return False


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'customer',
            phone TEXT DEFAULT '',
            address TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price INTEGER NOT NULL,
            original_price INTEGER NOT NULL,
            stock INTEGER NOT NULL DEFAULT 0,
            rating REAL NOT NULL DEFAULT 4.8,
            reviews_count INTEGER NOT NULL DEFAULT 0,
            sold_count INTEGER NOT NULL DEFAULT 0,
            badge TEXT DEFAULT '',
            image_url TEXT NOT NULL,
            description TEXT NOT NULL,
            variants TEXT DEFAULT '["Default"]',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            variant TEXT NOT NULL DEFAULT 'Default',
            quantity INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
            UNIQUE(user_id, product_id, variant)
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_code TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            customer_name TEXT NOT NULL,
            customer_phone TEXT NOT NULL,
            shipping_address TEXT NOT NULL,
            shipping_method TEXT NOT NULL,
            shipping_cost INTEGER NOT NULL,
            payment_method TEXT NOT NULL,
            promo_code TEXT DEFAULT '',
            discount_amount INTEGER NOT NULL DEFAULT 0,
            subtotal INTEGER NOT NULL,
            total_amount INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'Diproses',
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            product_image TEXT NOT NULL,
            category TEXT NOT NULL,
            variant TEXT NOT NULL,
            price INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE
        );
    """)

    # Seed users if empty
    if cur.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        now = datetime.now().isoformat()
        users = [
            ("Admin Lumiere", "admin@lumiere.id", hash_password("admin123"), "admin", "081200001111", "Jl. Sudirman No. 88, Jakarta Selatan", now),
            ("Raka Pratama", "raka@gmail.com", hash_password("user123"), "customer", "081234567890", "Jl. Kemang Raya No. 45, Jakarta Selatan", now),
            ("Sinta Dewi", "sinta@gmail.com", hash_password("user123"), "customer", "081398765432", "Jl. Dago No. 12, Bandung", now),
            ("Bima Nugroho", "bima@gmail.com", hash_password("user123"), "customer", "085711223344", "Jl. Malioboro No. 7, Yogyakarta", now),
        ]
        cur.executemany(
            "INSERT INTO users (name, email, password_hash, role, phone, address, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            users,
        )

    # Seed products if empty
    if cur.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        now = datetime.now().isoformat()
        products = [
            ("LMR-FSH-001", "Oversized Heavyweight Boxy Tee", "Fashion", 189000, 249000, 42, 4.9, 128, 340, "Best Seller",
             "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?auto=format&fit=crop&w=700&q=80",
             "Kaos boxy oversized berbahan cotton combed 20s heavyweight 260gsm. Potongan modern dengan kerah rib tebal yang tidak mudah melar.",
             '["Jet Black - M", "Jet Black - L", "Off White - M", "Off White - L", "Sage - L"]'),
            ("LMR-FSH-002", "Minimalist Trench Overshirt", "Fashion", 449000, 599000, 18, 4.8, 74, 152, "New Arrival",
             "https://images.unsplash.com/photo-1591047139829-d91aecb6caea?auto=format&fit=crop&w=700&q=80",
             "Outerwear bergaya editorial dengan material twill premium water-repellent. Cocok untuk layering kasual maupun semi-formal.",
             '["Beige - M", "Beige - L", "Charcoal - M", "Charcoal - XL"]'),
            ("LMR-FSH-003", "Pleated Wide-Leg Trousers", "Fashion", 329000, 399000, 5, 4.9, 96, 210, "Stok Terbatas",
             "https://images.unsplash.com/photo-1594633312681-425c7b97ccd1?auto=format&fit=crop&w=700&q=80",
             "Celana panjang wide-leg dengan detail lipit depan dan pinggang semi-elastis. Jatuh sempurna dan nyaman dipakai seharian.",
             '["Obsidian - 30", "Obsidian - 32", "Taupe - 30", "Taupe - 32"]'),
            ("LMR-HOM-001", "Nordic Oak Lounge Chair", "Home & Living", 1450000, 1890000, 9, 4.9, 43, 68, "Featured",
             "https://images.unsplash.com/photo-1567538096630-e0c55bd6374c?auto=format&fit=crop&w=700&q=80",
             "Kursi santai bergaya Skandinavia dengan rangka kayu oak solid dan bantalan linen boucle yang empuk.",
             '["Natural Oak", "Walnut Dark"]'),
            ("LMR-HOM-002", "Minimalist Ceramic Pour-Over Set", "Home & Living", 275000, 340000, 26, 4.8, 61, 145, "Trending",
             "https://images.unsplash.com/photo-1514228742587-6b1558fcca3d?auto=format&fit=crop&w=700&q=80",
             "Set cangkir dan dripper keramik matte buatan tangan untuk ritual kopi pagi yang estetik.",
             '["Matte Cream", "Stone Grey", "Amber Glaze"]'),
            ("LMR-HOM-003", "Ambient Sunset Smart Lamp", "Home & Living", 315000, 420000, 4, 4.7, 89, 230, "Promo",
             "https://images.unsplash.com/photo-1507473885765-e6ed057f782c?auto=format&fit=crop&w=700&q=80",
             "Lampu meja modern dengan kontrol sentuh & aplikasi, 16 juta warna ambient untuk kamar atau workspace kekinian.",
             '["Warm White", "RGB Smart"]'),
            ("LMR-ELC-001", "Studio ANC Wireless Headphones", "Electronics", 1299000, 1699000, 14, 4.9, 215, 412, "Top Rated",
             "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=700&q=80",
             "Headphone nirkabel dengan Hybrid Active Noise Cancellation 42dB, baterai 50 jam, dan spatial audio jernih.",
             '["Matte Black", "Silver Mist", "Sandstone"]'),
            ("LMR-ELC-002", "Tactile Mechanical Keyboard 75%", "Electronics", 899000, 1150000, 11, 4.9, 134, 289, "Hot",
             "https://images.unsplash.com/photo-1595225476474-87563907a212?auto=format&fit=crop&w=700&q=80",
             "Keyboard mekanikal gasket-mount 75% dengan koneksi tri-mode (Bluetooth/2.4G/USB-C) dan keycaps PBT double-shot.",
             '["Graphite - Linear", "Retro Cream - Tactile"]'),
            ("LMR-ELC-003", "Chronos AMOLED Smart Watch", "Electronics", 949000, 1299000, 22, 4.7, 102, 195, "New Arrival",
             "https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=700&q=80",
             "Smartwatch layar AMOLED 1.43 inci dengan GPS internal, pemantau detak jantung 24/7, dan tahan air 5ATM.",
             '["Midnight Strap", "Titanium Mesh"]'),
            ("LMR-FTW-001", "CloudRunner Knit Sneakers", "Footwear", 679000, 849000, 16, 4.8, 167, 320, "Best Seller",
             "https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=700&q=80",
             "Sneakers ringan dengan upper rajut breathable dan sol dual-density yang responsif untuk aktivitas harian.",
             '["Crimson - 41", "Crimson - 42", "Triple White - 42", "Triple Black - 43"]'),
            ("LMR-ACC-001", "Urban Nylon Crossbody Sling", "Accessories", 239000, 299000, 35, 4.8, 88, 275, "",
             "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=700&q=80",
             "Tas selempang minimalis berbahan cordura nylon anti-air dengan kompartemen tablet 11 inci dan resleting YKK.",
             '["Stealth Black", "Olive Drab"]'),
            ("LMR-ACC-002", "Acetate Polarized Sunglasses", "Accessories", 199000, 269000, 29, 4.7, 54, 140, "",
             "https://images.unsplash.com/photo-1572635196237-14b3f281503f?auto=format&fit=crop&w=700&q=80",
             "Kacamata hitam frame asetat premium dengan lensa polarized UV400 untuk perlindungan maksimal dan gaya effortless.",
             '["Tortoise", "Classic Black"]'),
        ]
        cur.executemany(
            """INSERT INTO products
            (sku, name, category, price, original_price, stock, rating, reviews_count, sold_count, badge, image_url, description, variants, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [p + (now,) for p in products],
        )

    # Seed sample historical orders so Admin Dashboard & Sales Reports have rich data immediately
    if cur.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0:
        sample_orders = [
            (2, "Raka Pratama", "081234567890", "Jl. Kemang Raya No. 45, Jakarta Selatan", "Express", 30000, "QRIS Instant", "KEKINIAN10", 18900, 189000, 200100, "Selesai", 6,
             [(1, "Oversized Heavyweight Boxy Tee", "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?auto=format&fit=crop&w=700&q=80", "Fashion", "Jet Black - L", 189000, 1)]),
            (3, "Sinta Dewi", "081398765432", "Jl. Dago No. 12, Bandung", "Reguler", 15000, "BCA Virtual Account", "", 0, 1299000, 1314000, "Selesai", 5,
             [(7, "Studio ANC Wireless Headphones", "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=700&q=80", "Electronics", "Matte Black", 1299000, 1)]),
            (4, "Bima Nugroho", "085711223344", "Jl. Malioboro No. 7, Yogyakarta", "Reguler", 15000, "GoPay", "", 0, 1450000, 1465000, "Selesai", 4,
             [(4, "Nordic Oak Lounge Chair", "https://images.unsplash.com/photo-1567538096630-e0c55bd6374c?auto=format&fit=crop&w=700&q=80", "Home & Living", "Natural Oak", 1450000, 1)]),
            (2, "Raka Pratama", "081234567890", "Jl. Kemang Raya No. 45, Jakarta Selatan", "Same Day", 45000, "QRIS Instant", "", 0, 899000, 944000, "Selesai", 3,
             [(8, "Tactile Mechanical Keyboard 75%", "https://images.unsplash.com/photo-1595225476474-87563907a212?auto=format&fit=crop&w=700&q=80", "Electronics", "Graphite - Linear", 899000, 1)]),
            (3, "Sinta Dewi", "081398765432", "Jl. Dago No. 12, Bandung", "Express", 30000, "Mandiri Virtual Account", "", 0, 679000, 709000, "Dikirim", 2,
             [(10, "CloudRunner Knit Sneakers", "https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=700&q=80", "Footwear", "Crimson - 42", 679000, 1)]),
            (4, "Bima Nugroho", "085711223344", "Jl. Malioboro No. 7, Yogyakarta", "Reguler", 15000, "QRIS Instant", "", 0, 764000, 779000, "Diproses", 1,
             [(2, "Minimalist Trench Overshirt", "https://images.unsplash.com/photo-1591047139829-d91aecb6caea?auto=format&fit=crop&w=700&q=80", "Fashion", "Beige - M", 449000, 1),
              (6, "Ambient Sunset Smart Lamp", "https://images.unsplash.com/photo-1507473885765-e6ed057f782c?auto=format&fit=crop&w=700&q=80", "Home & Living", "Warm White", 315000, 1)]),
            (2, "Raka Pratama", "081234567890", "Jl. Kemang Raya No. 45, Jakarta Selatan", "Reguler", 15000, "GoPay", "", 0, 514000, 529000, "Selesai", 0,
             [(5, "Minimalist Ceramic Pour-Over Set", "https://images.unsplash.com/photo-1514228742587-6b1558fcca3d?auto=format&fit=crop&w=700&q=80", "Home & Living", "Matte Cream", 275000, 1),
              (11, "Urban Nylon Crossbody Sling", "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=700&q=80", "Accessories", "Stealth Black", 239000, 1)]),
        ]
        for idx, o in enumerate(sample_orders, start=1):
            uid, cname, cphone, addr, smethod, scost, pmethod, pcode, disc, sub, tot, status, days_ago, items = o
            created = (datetime.now() - timedelta(days=days_ago, hours=idx)).isoformat()
            code = f"LMR-{(datetime.now() - timedelta(days=days_ago)).strftime('%Y%m%d')}-{100 + idx}"
            cur.execute(
                """INSERT INTO orders
                (order_code, user_id, customer_name, customer_phone, shipping_address, shipping_method, shipping_cost, payment_method, promo_code, discount_amount, subtotal, total_amount, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (code, uid, cname, cphone, addr, smethod, scost, pmethod, pcode, disc, sub, tot, status, created),
            )
            oid = cur.lastrowid
            for it in items:
                cur.execute(
                    """INSERT INTO order_items
                    (order_id, product_id, product_name, product_image, category, variant, price, quantity)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (oid, *it),
                )

    conn.commit()
    conn.close()
