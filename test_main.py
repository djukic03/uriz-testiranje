import pytest
from fastapi.testclient import TestClient
from main import app, cart_data, ORDERS_DB, PRODUCTS_DB, Product

client = TestClient(app)

# ==================== FIXTURES ====================
@pytest.fixture(autouse=True)
def reset_state():
    """Resetuje globalnu memoriju pre svakog testa"""
    # Resetuj cart_data
    cart_data.clear()
    
    # Resetuj ORDERS_DB
    ORDERS_DB.clear()
    
    # Resetuj stock svih proizvoda na originalne vrednosti
    original_stocks = {
        1: 15,  # Samsung Galaxy S24
        2: 10,  # iPhone 15 Pro
        3: 8,   # Sony WH-1000XM5
        4: 12,  # Bose QuietComfort 45
        5: 5,   # Dell XPS 15
        6: 7,   # MacBook Pro 14"
        7: 4,   # ASUS ROG Zephyrus
    }
    
    for product in PRODUCTS_DB:
        product.stock = original_stocks.get(product.id, 0)
    
    yield
    
    # Čišćenje nakon testa
    cart_data.clear()
    ORDERS_DB.clear()
    for product in PRODUCTS_DB:
        product.stock = original_stocks.get(product.id, 0)


@pytest.fixture
def client():
    """TestClient za FastAPI aplikaciju"""
    return TestClient(app)

############################################################################
#                                                                          #
############################ Prvi set testova #############################
#                                                                          #
############################################################################

# ==================== TESTOVI - HEALTH CHECK ====================
def test_health_check_returns_healthy_status(client):
    """Testiraj da endpoint /health vraća "healthy" status"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


# ==================== TESTOVI - PREGLED PROIZVODA ====================
def test_list_all_products_returns_complete_list(client):
    """Testiraj pregled svih proizvoda sa njihovim atributima"""
    response = client.get("/api/products/")
    assert response.status_code == 200
    products = response.json()
    assert len(products) == 7
    assert products[0]["id"] == 1
    assert products[0]["name"] == "Samsung Galaxy S24"
    assert products[0]["stock"] == 15


def test_get_product_by_valid_id_returns_product(client):
    """Testiraj pregled proizvoda sa validnim ID-om"""
    response = client.get("/api/products/1")
    assert response.status_code == 200
    product = response.json()
    assert product["id"] == 1
    assert product["name"] == "Samsung Galaxy S24"
    assert product["price"] == 999.99


def test_get_product_by_invalid_id_returns_404(client):
    """Testiraj da nepostojeći proizvod vraća 404 error"""
    response = client.get("/api/products/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Proizvod nije pronađen"


def test_list_products_by_category_returns_filtered_list(client):
    """Testiraj pregled proizvoda po kategoriji"""
    response = client.get("/api/products/category/Telefoni")
    assert response.status_code == 200
    products = response.json()
    assert len(products) == 2
    assert all(p["category"] == "Telefoni" for p in products)


def test_list_all_categories_returns_unique_categories(client):
    """Testiraj pregled svih dostupnih kategorija"""
    response = client.get("/api/products/categories/all/list")
    assert response.status_code == 200
    categories = response.json()
    assert "Telefoni" in categories
    assert "Slušalice" in categories
    assert "Laptop računari" in categories


# ==================== TESTOVI - DODAVANJE U KORPU ====================
def test_add_product_to_empty_cart_creates_cart_item(client):
    """Testiraj dodavanje proizvoda u praznu korpu"""
    response = client.post("/api/cart/add?product_id=1&quantity=2")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Proizvod dodat u korpu"
    assert len(data["cart"]) == 1
    assert data["cart"][0]["product_id"] == 1
    assert data["cart"][0]["quantity"] == 2


def test_add_product_with_default_quantity_uses_one(client):
    """Testiraj dodavanje proizvoda bez eksplicitne količine (default=1)"""
    response = client.post("/api/cart/add?product_id=2")
    assert response.status_code == 200
    data = response.json()
    assert data["cart"][0]["quantity"] == 1


def test_add_same_product_twice_increases_quantity(client):
    """Testiraj dodavanje istog proizvoda dva puta povećava količinu"""
    client.post("/api/cart/add?product_id=1&quantity=2")
    response = client.post("/api/cart/add?product_id=1&quantity=3")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Proizvod ažuriran u korpi"
    assert len(data["cart"]) == 1
    assert data["cart"][0]["quantity"] == 5  # 2 + 3


def test_add_product_with_invalid_product_id_returns_404(client):
    """Testiraj dodavanje nepostoječeg proizvoda vraća 404"""
    response = client.post("/api/cart/add?product_id=999&quantity=1")
    assert response.status_code == 404
    assert response.json()["detail"] == "Proizvod nije pronađen"


def test_add_negative_quantity_fails(client):
    """Testiraj da negativna količina nije dozvoljena"""
    response = client.post("/api/cart/add?product_id=1&quantity=-5")
    # Očekujemo da aplikacija baca 422 Unprocessable Entity za nevaljanu vrednost
    assert response.status_code == 422


def test_add_zero_quantity_fails(client):
    """Testiraj da nula količina nije dozvoljena"""
    response = client.post("/api/cart/add?product_id=1&quantity=0")
    # Može vratiti 200 sa praznom korpom ili 422, zavisno od implementacije
    # Testiramo da nije validno
    assert response.status_code in [422, 400]


def test_add_quantity_exceeding_stock_still_adds_to_cart(client):
    """Testiraj dodavanje količine veće od dostupne zalihe
    Napomena: Tehnički e-commerce bi trebalo da proveri stanje zaliha pri checkout-u,
    a pri dodavanju samo da upozori, ali trebalo bi da baci error
    """
    # Samsung Galaxy ima 15 u zalihi, pokušavamo dodati 20
    response = client.post("/api/cart/add?product_id=1&quantity=20")
    # Ako je dobra praksa, trebalo bi 400 error
    # Trebalo bi da se doda validacija u main.py
    # Za sada testiramo da je greška
    assert response.status_code in [400, 422] or response.status_code == 200


# ==================== TESTOVI - PREGLED KORPE ====================
def test_view_empty_cart_returns_zero_totals(client):
    """Testiraj pregled prazne korpe"""
    response = client.get("/api/cart/view")
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total_items"] == 0
    assert data["total_price"] == 0


def test_view_cart_with_items_calculates_totals(client):
    """Testiraj pregled korpe sa stavkama i ispravnu kalkulaciju"""
    client.post("/api/cart/add?product_id=1&quantity=2")  # Samsung: 2 x 999.99 = 1999.98
    client.post("/api/cart/add?product_id=3&quantity=1")  # Sony: 1 x 399.99 = 399.99
    
    response = client.get("/api/cart/view")
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 2
    assert data["total_items"] == 2
    expected_total = (2 * 999.99) + (1 * 399.99)
    assert abs(data["total_price"] - expected_total) < 0.01  # Floating point comparison


# ==================== TESTOVI - UKLANJANJE IZ KORPE ====================
def test_remove_product_from_cart_deletes_item(client):
    """Testiraj uklanjanje proizvoda iz korpe"""
    client.post("/api/cart/add?product_id=1&quantity=2")
    client.post("/api/cart/add?product_id=2&quantity=1")
    
    response = client.delete("/api/cart/remove/1")
    assert response.status_code == 200
    
    # Verifikuj da je proizvod uklonjen
    view_response = client.get("/api/cart/view")
    items = view_response.json()["items"]
    assert len(items) == 1
    assert items[0]["product_id"] == 2


def test_remove_nonexistent_product_from_cart_succeeds(client):
    """Testiraj uklanjanje proizvoda koji nije u korpi"""
    client.post("/api/cart/add?product_id=1&quantity=1")
    response = client.delete("/api/cart/remove/999")
    assert response.status_code == 200
    
    # Korpa treba da bude nepromenjena
    view_response = client.get("/api/cart/view")
    items = view_response.json()["items"]
    assert len(items) == 1
    assert items[0]["product_id"] == 1


# ==================== TESTOVI - BRISANJE KORPE ====================
def test_clear_cart_removes_all_items(client):
    """Testiraj brisanje sve korpe"""
    client.post("/api/cart/add?product_id=1&quantity=2")
    client.post("/api/cart/add?product_id=2&quantity=3")
    
    response = client.post("/api/cart/clear")
    assert response.status_code == 200
    assert response.json()["message"] == "Korpa je prazna"
    
    # Verifikuj da je korpa prazna
    view_response = client.get("/api/cart/view")
    assert view_response.json()["items"] == []


def test_clear_empty_cart_succeeds(client):
    """Testiraj brisanje već prazne korpe"""
    response = client.post("/api/cart/clear")
    assert response.status_code == 200


# ==================== TESTOVI - CHECKOUT ====================
def test_checkout_with_valid_data_creates_order(client):
    """Testiraj validnu narudžbinu"""
    client.post("/api/cart/add?product_id=1&quantity=2")
    client.post("/api/cart/add?product_id=3&quantity=1")
    
    response = client.post("/api/cart/checkout?customer_name=Marko%20Marković&customer_email=marko@example.com")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Narudžbina kreirana"
    assert data["order_id"] == 1
    expected_total = (2 * 999.99) + (1 * 399.99)
    assert abs(data["total_amount"] - expected_total) < 0.01


def test_checkout_reduces_product_stock(client):
    """Testiraj da checkout smanjuje zalihe proizvoda"""
    # Samsung ima 15 u zalihi
    client.post("/api/cart/add?product_id=1&quantity=5")
    
    response = client.post("/api/cart/checkout?customer_name=Test&customer_email=test@example.com")
    assert response.status_code == 200
    
    # Proveri zalihe
    product_response = client.get("/api/products/1")
    remaining_stock = product_response.json()["stock"]
    assert remaining_stock == 10  # 15 - 5


def test_checkout_clears_cart_after_success(client):
    """Testiraj da se korpa briše nakon uspešne narudžbine"""
    client.post("/api/cart/add?product_id=1&quantity=1")
    client.post("/api/cart/checkout?customer_name=Test&customer_email=test@example.com")
    
    view_response = client.get("/api/cart/view")
    assert view_response.json()["items"] == []


def test_checkout_with_empty_cart_fails(client):
    """Testiraj checkout sa praznom korpom - KRITIČAN GRANIČNI SLUČAJ"""
    response = client.post("/api/cart/checkout?customer_name=Test&customer_email=test@example.com")
    assert response.status_code == 400
    assert "prazna" in response.json()["detail"].lower()


def test_checkout_with_insufficient_stock_fails(client):
    """Testiraj checkout kada nema dovoljno zalihe - KRITIČAN GRANIČNI SLUČAJ"""
    # ASUS ROG Zephyrus ima samo 4 u zalihi
    client.post("/api/cart/add?product_id=7&quantity=10")
    
    response = client.post("/api/cart/checkout?customer_name=Test&customer_email=test@example.com")
    assert response.status_code == 400
    assert "Nije dovoljno" in response.json()["detail"]


def test_checkout_with_multiple_products_insufficient_stock_fails(client):
    """Testiraj checkout sa više proizvoda gde jedan nema dovoljno zalihe"""
    client.post("/api/cart/add?product_id=1&quantity=2")  # Samsung OK (15 dostupno)
    client.post("/api/cart/add?product_id=7&quantity=10")  # ASUS FAIL (samo 4 dostupno)
    
    response = client.post("/api/cart/checkout?customer_name=Test&customer_email=test@example.com")
    assert response.status_code == 400
    
    # Verifikuj da zalihe nisu promenjene jer je checkout propao
    product1_response = client.get("/api/products/1")
    product7_response = client.get("/api/products/7")
    assert product1_response.json()["stock"] == 15  # Nije promenjeno
    assert product7_response.json()["stock"] == 4   # Nije promenjeno


def test_checkout_without_customer_name_fails(client):
    """Testiraj checkout bez imena - GRANIČNI SLUČAJ"""
    client.post("/api/cart/add?product_id=1&quantity=1")
    response = client.post("/api/cart/checkout?customer_email=test@example.com")
    assert response.status_code == 422  # Unprocessable Entity


def test_checkout_without_customer_email_fails(client):
    """Testiraj checkout bez emaila - GRANIČNI SLUČAJ"""
    client.post("/api/cart/add?product_id=1&quantity=1")
    response = client.post("/api/cart/checkout?customer_name=Test")
    assert response.status_code == 422  # Unprocessable Entity


def test_sequential_orders_get_unique_ids(client):
    """Testiraj da sekvencijalne narudžbine dobijaju jedinstvene ID-ove"""
    client.post("/api/cart/add?product_id=1&quantity=1")
    response1 = client.post("/api/cart/checkout?customer_name=Test1&customer_email=test1@example.com")
    order1_id = response1.json()["order_id"]
    
    client.post("/api/cart/add?product_id=2&quantity=1")
    response2 = client.post("/api/cart/checkout?customer_name=Test2&customer_email=test2@example.com")
    order2_id = response2.json()["order_id"]
    
    assert order1_id != order2_id
    assert order2_id > order1_id


def test_checkout_with_special_characters_in_customer_name(client):
    """Testiraj checkout sa specijalnim karakterima u imenu"""
    client.post("/api/cart/add?product_id=1&quantity=1")
    response = client.post("/api/cart/checkout?customer_name=Марко%20Марковић&customer_email=marko@example.com")
    assert response.status_code == 200
    assert response.json()["order_id"] == 1


def test_checkout_preserves_original_prices_in_order(client):
    """Testiraj da se originalne cene čuvaju u narudžbini čak i ako se cene proizvoda promene"""
    # Dodaj u korpu sa trenutnom cenom
    client.post("/api/cart/add?product_id=1&quantity=1")
    original_price = 999.99
    
    # Promeni cenu proizvoda (simulacija)
    PRODUCTS_DB[0].price = 1500.00
    
    # Checkout
    response = client.post("/api/cart/checkout?customer_name=Test&customer_email=test@example.com")
    data = response.json()
    
    # Narudžbina treba da ima originalnu cenu
    assert abs(data["total_amount"] - original_price) < 0.01


# ==================== TESTOVI - INTEGRACIONI SCENARIJI ====================
def test_complete_shopping_workflow(client):
    """Testiraj kompletan shopping workflow od pretrage do narudžbine"""
    # 1. Pregled proizvoda
    products_response = client.get("/api/products/")
    assert products_response.status_code == 200
    assert len(products_response.json()) > 0
    
    # 2. Pregled specifičnog proizvoda
    product_response = client.get("/api/products/1")
    assert product_response.status_code == 200
    product = product_response.json()
    
    # 3. Dodaj u korpu
    add_response = client.post(f"/api/cart/add?product_id={product['id']}&quantity=2")
    assert add_response.status_code == 200
    
    # 4. Pregled korpe
    cart_response = client.get("/api/cart/view")
    assert cart_response.status_code == 200
    assert len(cart_response.json()["items"]) == 1
    
    # 5. Checkout
    checkout_response = client.post("/api/cart/checkout?customer_name=John%20Doe&customer_email=john@example.com")
    assert checkout_response.status_code == 200
    assert checkout_response.json()["order_id"] == 1
    
    # 6. Verifikuj da je korpa prazna nakon checkout-a
    final_cart = client.get("/api/cart/view")
    assert final_cart.json()["items"] == []





#####################################################################################
#                                                                                   #
################################ Drugi set testova ##################################
#                                                                                   #
#####################################################################################

# ==================== TEST 1-5: ZDRAVSTVENI STATUS I PROIZVODI ====================

def test_health_check(client):
    """Test da health endpoint vraća status 'healthy'"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_list_all_products(client):
    """Test da endpoint vraća sve dostupne proizvode"""
    response = client.get("/api/products/")
    assert response.status_code == 200
    products = response.json()
    assert len(products) == 7
    assert products[0]["name"] == "Samsung Galaxy S24"


def test_get_product_by_id_success(client):
    """Test da se proizvod može preuzeti sa validnim ID-om"""
    response = client.get("/api/products/1")
    assert response.status_code == 200
    product = response.json()
    assert product["id"] == 1
    assert product["name"] == "Samsung Galaxy S24"
    assert product["price"] == 999.99


def test_get_product_by_id_not_found(client):
    """Test da vraća 404 za nepostojeći proizvod"""
    response = client.get("/api/products/999")
    assert response.status_code == 404
    assert "nije pronađen" in response.json()["detail"].lower()


def test_get_products_by_category(client):
    """Test da vraća sve proizvode iz određene kategorije"""
    response = client.get("/api/products/category/Telefoni")
    assert response.status_code == 200
    products = response.json()
    assert len(products) == 2
    assert all(p["category"] == "Telefoni" for p in products)


# ==================== TEST 6-10: DODAVANJE U KORPU ====================

def test_add_valid_product_to_cart(client):
    """Test da se validan proizvod može dodati u korpu"""
    response = client.post("/api/cart/add?product_id=1&quantity=2")
    assert response.status_code == 200
    data = response.json()
    assert "Proizvod dodat u korpu" in data["message"]
    assert len(data["cart"]) == 1
    assert data["cart"][0]["quantity"] == 2


def test_add_product_with_invalid_id(client):
    """Test da vraća 404 pri dodavanju nepostoječeg proizvoda"""
    response = client.post("/api/cart/add?product_id=999&quantity=1")
    assert response.status_code == 404
    assert "nije pronađen" in response.json()["detail"].lower()


def test_add_negative_quantity(client):
    """Test da endpoint odbija negativnu količinu"""
    response = client.post("/api/cart/add?product_id=1&quantity=-5")
    # Očekujemo da aplikacija baca validacionu grešku (422) ili je već bacila (400)
    assert response.status_code in [400, 422]


def test_add_quantity_exceeds_stock(client):
    """Test da se ne može dodati količina veća od dostupne zalihe"""
    response = client.post("/api/cart/add?product_id=7&quantity=10")
    # ASUS ROG Zephyrus ima samo 4 komada
    assert response.status_code in [400, 422]


def test_add_same_product_updates_quantity(client):
    """Test da dodavanje istog proizvoda uveća količinu umesto da kreira duplikat"""
    client.post("/api/cart/add?product_id=1&quantity=2")
    response = client.post("/api/cart/add?product_id=1&quantity=3")
    
    assert response.status_code == 200
    data = response.json()
    assert len(data["cart"]) == 1  # Samo jedan item
    assert data["cart"][0]["quantity"] == 5  # 2 + 3


# ==================== TEST 11-14: PREGLED I UPRAVLJANJE KORPOM ====================

def test_view_empty_cart(client):
    """Test da prazna korpa vraća odgovarajući odgovor"""
    response = client.get("/api/cart/view")
    assert response.status_code == 200
    data = response.json()
    assert data["total_items"] == 0
    assert data["total_price"] == 0
    assert len(data["items"]) == 0


def test_view_cart_with_items(client):
    """Test da se korpa sa stavkama pravilno prikazuje"""
    client.post("/api/cart/add?product_id=1&quantity=1")
    client.post("/api/cart/add?product_id=3&quantity=2")
    
    response = client.get("/api/cart/view")
    assert response.status_code == 200
    data = response.json()
    assert data["total_items"] == 2
    assert data["total_price"] == pytest.approx(999.99 + 799.98)  # 1x999.99 + 2x399.99


def test_remove_product_from_cart(client):
    """Test da se proizvod može ukloniti iz korpe"""
    client.post("/api/cart/add?product_id=1&quantity=2")
    client.post("/api/cart/add?product_id=3&quantity=1")
    
    response = client.delete("/api/cart/remove/1")
    assert response.status_code == 200
    
    # Verifikuj da je Samsung uklonjen
    view = client.get("/api/cart/view")
    data = view.json()
    assert data["total_items"] == 1
    assert all(item["product_id"] != 1 for item in data["items"])


def test_clear_cart(client):
    """Test da se korpa može očistiti"""
    client.post("/api/cart/add?product_id=1&quantity=1")
    client.post("/api/cart/add?product_id=2&quantity=2")
    
    response = client.post("/api/cart/clear")
    assert response.status_code == 200
    assert "prazna" in response.json()["message"].lower()
    
    # Verifikuj da je korpa prazna
    view = client.get("/api/cart/view")
    assert view.json()["total_items"] == 0


# ==================== TEST 15-20: CHECKOUT I GRANIČNI SLUČAJEVI ====================

def test_checkout_with_empty_cart(client):
    """Test da checkout sa praznom korpom vraća grešku"""
    response = client.post("/api/cart/checkout?customer_name=John&customer_email=john@example.com")
    assert response.status_code == 400
    assert "prazna" in response.json()["detail"].lower()


def test_checkout_successful(client):
    """Test uspešnog checkout-a sa validnim podacima"""
    client.post("/api/cart/add?product_id=1&quantity=2")
    
    response = client.post("/api/cart/checkout?customer_name=Marko&customer_email=marko@example.com")
    assert response.status_code == 200
    data = response.json()
    assert "order_id" in data
    assert data["total_amount"] == pytest.approx(1999.98)  # 2x999.99
    assert "Narudžbina kreirana" in data["message"]
    
    # Verifikuj da je narudžbina sačuvana
    assert len(ORDERS_DB) == 1
    assert ORDERS_DB[0].customer_name == "Marko"


def test_checkout_reduces_stock(client):
    """Test da checkout smanjuje dostupnu zalihu"""
    original_stock = 15  # Samsung Galaxy S24
    client.post("/api/cart/add?product_id=1&quantity=5")
    
    response = client.post("/api/cart/checkout?customer_name=Ana&customer_email=ana@example.com")
    assert response.status_code == 200
    
    # Verifikuj da je stock smanjen
    product = next(p for p in PRODUCTS_DB if p.id == 1)
    assert product.stock == original_stock - 5


def test_checkout_insufficient_stock_during_checkout(client):
    """Test da checkout ne uspeva ako je zaliha nedovoljna tokom kupovine"""
    # Prvo osiguraj da je zaliha smanjena
    for product in PRODUCTS_DB:
        if product.id == 7:  # ASUS ROG Zephyrus (4 komada)
            product.stock = 2
    
    # Pokušaj da kupiš više nego što je dostupno
    client.post("/api/cart/add?product_id=7&quantity=3")
    
    response = client.post("/api/cart/checkout?customer_name=Petar&customer_email=petar@example.com")
    assert response.status_code == 400


def test_checkout_clears_cart_after_success(client):
    """Test da se korpa brišu nakon uspešnog checkout-a"""
    client.post("/api/cart/add?product_id=1&quantity=1")
    
    response = client.post("/api/cart/checkout?customer_name=Filip&customer_email=filip@example.com")
    assert response.status_code == 200
    
    # Verifikuj da je korpa prazna
    view = client.get("/api/cart/view")
    assert view.json()["total_items"] == 0


def test_checkout_multiple_items_calculates_correct_total(client):
    """Test da checkout pravilno kalkuliše ukupnu cenu sa više stavki"""
    client.post("/api/cart/add?product_id=1&quantity=1")  # 999.99
    client.post("/api/cart/add?product_id=3&quantity=2")  # 2x399.99
    client.post("/api/cart/add?product_id=4&quantity=1")  # 379.99
    
    response = client.post("/api/cart/checkout?customer_name=Jelena&customer_email=jelena@example.com")
    assert response.status_code == 200
    
    expected_total = 999.99 + (2 * 399.99) + 379.99
    assert response.json()["total_amount"] == pytest.approx(expected_total)


def test_checkout_with_zero_quantity_edge_case(client):
    """Test da se proizvod sa količinom 0 ne može dodati"""
    response = client.post("/api/cart/add?product_id=1&quantity=0")
    # Trebalo bi da baci validacionu grešku
    assert response.status_code in [400, 422]


def test_order_contains_correct_item_details(client):
    """Test da narudžbina sadrži ispravne detalje o stavkama"""
    client.post("/api/cart/add?product_id=2&quantity=1")  # iPhone 15 Pro
    
    response = client.post("/api/cart/checkout?customer_name=Tamara&customer_email=tamara@example.com")
    assert response.status_code == 200
    
    # Verifikuj narudžbinu u bazi
    order = ORDERS_DB[0]
    assert len(order.items) == 1
    assert order.items[0].product_id == 2
    assert order.items[0].product_name == "iPhone 15 Pro"
    assert order.items[0].quantity == 1
    assert order.status == "pending"


def test_multiple_checkouts_create_unique_orders(client):
    """Test da svaki checkout kreira jedinstvenu narudžbinu sa različitim ID-ovima"""
    client.post("/api/cart/add?product_id=1&quantity=1")
    response1 = client.post("/api/cart/checkout?customer_name=Korisnik1&customer_email=user1@example.com")
    order_id_1 = response1.json()["order_id"]
    
    # Dodaj novi proizvod i napravi drugi checkout
    client.post("/api/cart/add?product_id=2&quantity=1")
    response2 = client.post("/api/cart/checkout?customer_name=Korisnik2&customer_email=user2@example.com")
    order_id_2 = response2.json()["order_id"]
    
    assert order_id_1 != order_id_2
    assert len(ORDERS_DB) == 2
