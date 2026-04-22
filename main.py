from fastapi import FastAPI, HTTPException, Request
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict
from pathlib import Path

# ==================== MODELI ====================
class Product(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str
    price: float
    description: str
    image_url: str
    stock: int


class CartItem(BaseModel):
    product_id: int
    product_name: str
    price: float
    quantity: int

    def total_price(self) -> float:
        return self.price * self.quantity


class Order(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_name: str
    customer_email: str
    items: list[CartItem]
    total_amount: float
    status: str = "pending"


# ==================== BAZA PODATAKA ====================
PRODUCTS_DB = [
    Product(id=1, name="Samsung Galaxy S24", category="Telefoni", price=999.99,
            description="Najnoviji Samsung Galaxy sa 6.2\" AMOLED ekranom", image_url="/static/phone1.jpg", stock=15),
    Product(id=2, name="iPhone 15 Pro", category="Telefoni", price=1199.99,
            description="Apple iPhone 15 Pro sa A17 Pro čipom", image_url="/static/phone2.jpg", stock=10),
    Product(id=3, name="Sony WH-1000XM5", category="Slušalice", price=399.99,
            description="Premium bežične slušalice sa aktivnom kancelajacijom buke", image_url="/static/headphones1.jpg", stock=8),
    Product(id=4, name="Bose QuietComfort 45", category="Slušalice", price=379.99,
            description="Komforne bežične slušalice sa odličnim zvukom", image_url="/static/headphones2.jpg", stock=12),
    Product(id=5, name="Dell XPS 15", category="Laptop računari", price=1899.99,
            description="Profesionalni laptop sa Intel Core i7, RTX 4050, 16GB RAM", image_url="/static/laptop1.jpg", stock=5),
    Product(id=6, name="MacBook Pro 14\"", category="Laptop računari", price=1999.99,
            description="Apple MacBook Pro sa M3 Max čipom, 18GB RAM", image_url="/static/laptop2.jpg", stock=7),
    Product(id=7, name="ASUS ROG Zephyrus", category="Laptop računari", price=2299.99,
            description="Gaming laptop sa RTX 4090, Intel Core i9", image_url="/static/laptop3.jpg", stock=4),
]

ORDERS_DB = []
cart_data = []


# ==================== HELPER FUNKCIJE ====================
def get_all_products():
    return PRODUCTS_DB


def get_product_by_id(product_id: int):
    for product in PRODUCTS_DB:
        if product.id == product_id:
            return product
    return None


def get_products_by_category(category: str):
    return [p for p in PRODUCTS_DB if p.category.lower() == category.lower()]


def get_categories():
    return sorted(list(set(p.category for p in PRODUCTS_DB)))


def update_product_stock(product_id: int, quantity: int) -> bool:
    product = get_product_by_id(product_id)
    if product and product.stock >= quantity:
        product.stock -= quantity
        return True
    return False


# ==================== APLIKACIJA ====================
app = FastAPI(title="PC Equipment Shop", version="1.0.0")
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


# ==================== HTML RUTE ====================
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {
        "request": request,
        "products": get_all_products(),
        "categories": get_categories()
    })


@app.get("/product/{product_id}", response_class=HTMLResponse)
async def product_detail(request: Request, product_id: int):
    product = get_product_by_id(product_id)
    if not product:
        return templates.TemplateResponse("404.html", {"request": request}, status_code=404)
    return templates.TemplateResponse("product_detail.html", {
        "request": request,
        "product": product
    })


@app.get("/category/{category}", response_class=HTMLResponse)
async def category_page(request: Request, category: str):
    return templates.TemplateResponse("category.html", {
        "request": request,
        "category": category,
        "products": get_products_by_category(category),
        "categories": get_categories()
    })


@app.get("/cart", response_class=HTMLResponse)
async def view_cart_page(request: Request):
    return templates.TemplateResponse("cart.html", {"request": request})


@app.get("/checkout", response_class=HTMLResponse)
async def checkout_page(request: Request):
    return templates.TemplateResponse("checkout.html", {"request": request})


# ==================== API RUTE - PROIZVODI ====================
@app.get("/api/products/", response_model=list[Product])
async def list_products():
    return get_all_products()


@app.get("/api/products/{product_id}", response_model=Product)
async def get_product(product_id: int):
    product = get_product_by_id(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Proizvod nije pronađen")
    return product


@app.get("/api/products/category/{category}", response_model=list[Product])
async def list_by_category(category: str):
    return get_products_by_category(category)


@app.get("/api/products/categories/all/list", response_model=list[str])
async def list_categories():
    return get_categories()


# ==================== API RUTE - KORPA ====================
@app.post("/api/cart/add")
async def add_to_cart(product_id: int, quantity: int = 1):

    product = get_product_by_id(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Proizvod nije pronađen")

    for item in cart_data:
        if item.product_id == product_id:
            item.quantity += quantity
            return {"message": "Proizvod ažuriran u korpi", "cart": cart_data}

    cart_item = CartItem(product_id=product_id, product_name=product.name,
                         price=product.price, quantity=quantity)
    cart_data.append(cart_item)
    return {"message": "Proizvod dodat u korpu", "cart": cart_data}


@app.get("/api/cart/view")
async def view_cart():
    total = sum(item.total_price() for item in cart_data)
    return {"items": cart_data, "total_items": len(cart_data), "total_price": total}


@app.delete("/api/cart/remove/{product_id}")
async def remove_from_cart(product_id: int):
    global cart_data
    cart_data = [item for item in cart_data if item.product_id != product_id]
    return {"message": "Proizvod uklonjen iz korpe"}


@app.post("/api/cart/clear")
async def clear_cart():
    global cart_data
    cart_data = []
    return {"message": "Korpa je prazna"}


@app.post("/api/cart/checkout")
async def checkout(customer_name: str, customer_email: str):
    if not cart_data:
        raise HTTPException(status_code=400, detail="Korpa je prazna")

    for item in cart_data:
        if not update_product_stock(item.product_id, item.quantity):
            raise HTTPException(status_code=400, detail=f"Nije dovoljno {item.product_name}")

    total_amount = sum(item.total_price() for item in cart_data)
    order = Order(id=len(ORDERS_DB) + 1, customer_name=customer_name,
                  customer_email=customer_email, items=cart_data.copy(),
                  total_amount=total_amount, status="pending")

    ORDERS_DB.append(order)
    cart_data.clear()

    return {"message": "Narudžbina kreirana", "order_id": order.id, "total_amount": total_amount}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)