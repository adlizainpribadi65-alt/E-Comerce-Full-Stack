# ✦ A'dosy Shop — E-Commerce Full Stack

Aplikasi e-commerce modern full-stack berbasis **Python + SQLite + Vanilla JS** dengan desain glassmorphism dark mode kekinian dan fitur lengkap siap pakai.

## 🚀 Cara Menjalankan

### Prasyarat
- Python 3.8+
- Tidak butuh library tambahan (semua stdlib)

### Langkah

```bash
# Masuk ke direktori proyek
cd E-Comerce-Full-Stack

# Jalankan server (database dibuat otomatis dengan 0 produk awal)
python server.py
```

Buka browser → **http://localhost:7891**

---

## 🔐 Akun Demo

| Peran | Email | Password |
|-------|-------|----------|
| Admin | `admin@adosyshop.com` | `admin123` |
| Customer | `raka@gmail.com` | `user123` |
| Customer | `sinta@gmail.com` | `user123` |

---

## ✅ Fitur Lengkap

- 🔐 **Login, Registrasi & Profil** — Auth berbasis session cookie dengan password hashing PBKDF2 + edit profil tersimpan ke database
- 🛍️ **Katalog Produk & Kategori** — Filter kategori, pencarian real-time, sorting multi-kriteria, dan empty state siap produksi
- ❤️ **Wishlist / Favorit** — Simpan produk favorit ke daftar keinginan dengan badge notifikasi
- 🎟️ **Voucher & Promo Center** — `ADOSY10`, `ADOSY50K`, `NEWUSER20`, `GRATIS ONGKIR` dengan salin kode 1-klik
- 🚚 **Lacak Pesanan (Order Tracking)** — Pelacakan status pesanan real-time via kode order (`ADS-...`) dengan timeline visual
- 🛒 **Keranjang Belanja & Checkout** — Slide drawer, pilihan ongkir, 8 metode pembayaran, kode promo
- 💬 **Customer Support 24/7 & FAQ** — Floating WhatsApp CS & bagian Tanya Jawab (FAQ) + Newsletter
- ⚙️ **Dashboard Admin Lengkap**
  - 📊 Statistik revenue, order, pelanggan, produk
  - 🛍️ CRUD produk dengan fitur *Isi Contoh Cepat*
  - 📋 Manajemen pesanan + ubah status
  - 👥 Data pelanggan & Laporan penjualan harian/kategori

---

## 🏗️ Struktur Project

```
E-Comerce-Full-Stack/
├── server.py        ← Backend HTTP server (Python stdlib)
├── db.py            ← SQLite schema + seed akun demo (0 produk awal)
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
