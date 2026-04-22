# PC Equipment Shop

Jednostavna e-commerce aplikacija sa FastAPI i Jinja2.

## 🚀 Pokretanje

```bash
# Instaliraj zavisnosti
pip install -r requirements.txt

# Pokreni aplikaciju
python main.py
```

Aplikacija će biti dostupna na: **http://127.0.0.1:8000**

## 📁 Struktura

```
.
├── main.py              # Cela aplikacija
├── templates/           # HTML stranice
├── requirements.txt     # Zavisnosti
└── README.md           # Ova datoteka
```

## 🛍️ Proizvodi

- Telefoni: Samsung Galaxy S24, iPhone 15 Pro
- Slušalice: Sony WH-1000XM5, Bose QuietComfort 45
- Laptop računari: Dell XPS 15, MacBook Pro, ASUS ROG Zephyrus

## 📚 API

### Proizvodi
- `GET /api/products/` - Svi proizvodi
- `GET /api/products/{id}` - Proizvod po ID-u
- `GET /api/products/category/{name}` - Po kategoriji

### Korpa
- `POST /api/cart/add?product_id={id}&quantity={qty}` - Dodaj u korpu
- `GET /api/cart/view` - Pregled korpe
- `DELETE /api/cart/remove/{id}` - Ukloni iz korpe
- `POST /api/cart/checkout` - Kreiraj narudžbinu

## 🌐 Stranice

- `/` - Početna
- `/product/{id}` - Detaljni prikaz
- `/category/{name}` - Po kategoriji
- `/cart` - Korpa
- `/checkout` - Završetak kupovine
