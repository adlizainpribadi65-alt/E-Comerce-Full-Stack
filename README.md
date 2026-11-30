# ✦ Lumiere E-Commerce Full Stack

Aplikasi e-commerce modern full-stack berbasis **Python + SQLite + Vanilla JS** dengan desain glassmorphism dark mode kekinian.

## 🚀 Cara Menjalankan

### Prasyarat
- Python 3.8+
- Tidak butuh library tambahan (semua stdlib)

### Langkah

```bash
# Clone repo
git clone https://github.com/adlizainpribadi65-alt/E-Comerce-Full-Stack.git
cd E-Comerce-Full-Stack

# Jalankan server (database & seed data dibuat otomatis)
python server.py
```

Buka browser → **http://localhost:7891**

---

## 🔐 Akun Demo

| Peran | Email | Password |
|-------|-------|----------|
| Admin | `admin@lumiere.id` | `admin123` |
| Customer | `raka@gmail.com` | `user123` |
| Customer | `sinta@gmail.com` | `user123` |

---

## ✅ Fitur Lengkap

- 🔐 **Login & Registrasi** — Auth berbasis session cookie dengan password hashing PBKDF2
- 🛍️ **Katalog Produk** — Filter kategori, pencarian real-time, sorting multi-kriteria
- 🔍 **Detail Produk** — Galeri, varian, jumlah, quick-add ke keranjang
- 🛒 **Keranjang Belanja** — Slide drawer, update quantity, hapus item
- 💳 **Checkout** — Pilihan ongkir, 8 metode pembayaran, kode promo
- 🎁 **Kode Promo** — `KEKINIAN10`, `LUMIERE50K`, `NEWUSER20`, `GRATIS ONGKIR`
- 📦 **Riwayat Pesanan** — Filter per status, detail lengkap per order
- ⚙️ **Dashboard Admin**
  - 📊 Statistik revenue, order, pelanggan, produk
  - 🛍️ CRUD produk dengan manajemen stok
  - 📋 Semua pesanan + ubah status
  - 👥 Data pelanggan lengkap
  - 📈 Laporan penjualan harian & per kategori

---

## 🏗️ Struktur Project

```
lumiere-commerce/
├── server.py        ← Backend HTTP server (Python stdlib)
├── db.py            ← SQLite schema + seed data otomatis
├── .gitignore
├── README.md
└── static/
    └── index.html   ← Full SPA frontend (HTML + CSS + Vanilla JS)
```

## 🛠️ Tech Stack

| Layer | Teknologi |
|-------|-----------|
| Backend | Python 3 (`http.server`, `sqlite3`, `hashlib`) |
| Database | SQLite 3 |
| Frontend | HTML5 + CSS3 (Glassmorphism) + Vanilla JS |
| Auth | Session cookie + PBKDF2 password hashing |
| Design | Dark mode, glassmorphism, responsive |

## 🎨 Design Highlights

- **Dark glassmorphism** dengan palette ungu-pink gradient
- **Animated hero** dengan floating orbs
- **Hover micro-interactions** pada product cards
- **Cart drawer** dengan smooth slide animation
- **Fully responsive** mobile-first

---

Made with ❤️ in Indonesia · 2026
