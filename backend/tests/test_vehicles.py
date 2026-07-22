"""Tests for vehicle inventory CRUD, search, purchase, and restock."""


def make_vehicle(client, headers, **overrides):
    payload = {
        "make": "Toyota", "model": "Corolla", "category": "Sedan",
        "price": 22000.0, "quantity": 5,
    }
    payload.update(overrides)
    return client.post("/api/vehicles", json=payload, headers=headers)


# ---------- Access control ----------

def test_list_vehicles_requires_auth(client):
    response = client.get("/api/vehicles")
    assert response.status_code == 401


def test_add_vehicle_requires_auth(client):
    response = client.post("/api/vehicles", json={
        "make": "Honda", "model": "Civic", "category": "Sedan", "price": 20000, "quantity": 3
    })
    assert response.status_code == 401


# ---------- Create & list ----------

def test_add_vehicle_succeeds_when_authenticated(client, auth_headers):
    response = make_vehicle(client, auth_headers)
    assert response.status_code == 201
    body = response.json()
    assert body["make"] == "Toyota"
    assert body["quantity"] == 5
    assert "id" in body


def test_list_vehicles_returns_created_vehicles(client, auth_headers):
    make_vehicle(client, auth_headers, model="Corolla")
    make_vehicle(client, auth_headers, model="Camry")
    response = client.get("/api/vehicles", headers=auth_headers)
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_add_vehicle_with_negative_price_is_rejected(client, auth_headers):
    response = make_vehicle(client, auth_headers, price=-100)
    assert response.status_code == 422


# ---------- Search ----------

def test_search_vehicles_by_make(client, auth_headers):
    make_vehicle(client, auth_headers, make="Toyota", model="Corolla")
    make_vehicle(client, auth_headers, make="Honda", model="Civic")
    response = client.get("/api/vehicles/search?make=Toyota", headers=auth_headers)
    assert response.status_code == 200
    results = response.json()
    assert len(results) == 1
    assert results[0]["make"] == "Toyota"


def test_search_vehicles_by_price_range(client, auth_headers):
    make_vehicle(client, auth_headers, model="Cheap", price=10000)
    make_vehicle(client, auth_headers, model="Pricey", price=90000)
    response = client.get("/api/vehicles/search?min_price=50000", headers=auth_headers)
    results = response.json()
    assert len(results) == 1
    assert results[0]["model"] == "Pricey"


def test_search_vehicles_by_category(client, auth_headers):
    make_vehicle(client, auth_headers, category="SUV", model="RAV4")
    make_vehicle(client, auth_headers, category="Sedan", model="Corolla")
    response = client.get("/api/vehicles/search?category=SUV", headers=auth_headers)
    results = response.json()
    assert len(results) == 1
    assert results[0]["category"] == "SUV"


# ---------- Update ----------

def test_update_vehicle_changes_fields(client, auth_headers):
    created = make_vehicle(client, auth_headers).json()
    response = client.put(
        f"/api/vehicles/{created['id']}", json={"price": 25000}, headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["price"] == 25000
    assert response.json()["make"] == "Toyota"  # unchanged


def test_update_nonexistent_vehicle_returns_404(client, auth_headers):
    response = client.put("/api/vehicles/9999", json={"price": 1000}, headers=auth_headers)
    assert response.status_code == 404


# ---------- Delete (admin only) ----------

def test_delete_vehicle_requires_admin(client, auth_headers):
    created = make_vehicle(client, auth_headers).json()
    response = client.delete(f"/api/vehicles/{created['id']}", headers=auth_headers)
    assert response.status_code == 403


def test_admin_can_delete_vehicle(client, auth_headers, admin_headers):
    created = make_vehicle(client, auth_headers).json()
    response = client.delete(f"/api/vehicles/{created['id']}", headers=admin_headers)
    assert response.status_code == 204
    get_response = client.get("/api/vehicles", headers=auth_headers)
    assert len(get_response.json()) == 0


# ---------- Purchase ----------

def test_purchase_vehicle_decreases_quantity(client, auth_headers):
    created = make_vehicle(client, auth_headers, quantity=3).json()
    response = client.post(f"/api/vehicles/{created['id']}/purchase", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["vehicle"]["quantity"] == 2


def test_purchase_out_of_stock_vehicle_fails(client, auth_headers):
    created = make_vehicle(client, auth_headers, quantity=0).json()
    response = client.post(f"/api/vehicles/{created['id']}/purchase", headers=auth_headers)
    assert response.status_code == 400


def test_purchase_nonexistent_vehicle_returns_404(client, auth_headers):
    response = client.post("/api/vehicles/9999/purchase", headers=auth_headers)
    assert response.status_code == 404


# ---------- Restock (admin only) ----------

def test_restock_requires_admin(client, auth_headers):
    created = make_vehicle(client, auth_headers).json()
    response = client.post(
        f"/api/vehicles/{created['id']}/restock", json={"amount": 5}, headers=auth_headers
    )
    assert response.status_code == 403


def test_admin_can_restock_vehicle(client, auth_headers, admin_headers):
    created = make_vehicle(client, auth_headers, quantity=2).json()
    response = client.post(
        f"/api/vehicles/{created['id']}/restock", json={"amount": 10}, headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()["quantity"] == 12
