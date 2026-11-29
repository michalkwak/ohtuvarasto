import pytest

from app import app, warehouses


@pytest.fixture(autouse=True)
def clear_warehouses():
    warehouses.clear()
    yield
    warehouses.clear()


@pytest.fixture
def client():
    app.config["TESTING"] = True
    return app.test_client()


def create_warehouse(client, name="Main", volume="10"):
    return client.post("/warehouses", data={"name": name, "volume": volume})


def test_index_shows_empty_message(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"No warehouses yet" in response.data


def test_create_warehouse_shows_it_with_zero_balance(client):
    response = create_warehouse(client, "Cold storage", "12")

    assert response.status_code == 302
    page = client.get("/")
    assert b"Cold storage" in page.data
    assert b"Balance: 0" in page.data
    assert b"Volume: 12.0" in page.data


def test_create_multiple_warehouses(client):
    create_warehouse(client, "First", "10")
    create_warehouse(client, "Second", "20")

    page = client.get("/")
    assert b"First" in page.data
    assert b"Second" in page.data
    assert len(warehouses) == 2


@pytest.mark.parametrize(
    ("name", "volume"),
    [
        ("", "10"),
        ("   ", "10"),
        ("Valid name", "not-a-number"),
        ("Valid name", "0"),
        ("Valid name", "-2"),
    ],
)
def test_invalid_warehouse_is_rejected(client, name, volume):
    response = create_warehouse(client, name, volume)

    assert response.status_code == 400
    assert b"role=\"alert\"" in response.data
    assert warehouses == {}


def test_add_stock_and_cap_at_volume(client):
    create_warehouse(client)
    client.post("/warehouses/1/add", data={"amount": "7"})
    assert warehouses[1]["warehouse"].saldo == 7

    response = client.post("/warehouses/1/add", data={"amount": "8"})

    assert response.status_code == 302
    assert warehouses[1]["warehouse"].saldo == 10


def test_take_stock_and_empty_warehouse(client):
    create_warehouse(client)
    client.post("/warehouses/1/add", data={"amount": "7"})
    client.post("/warehouses/1/take", data={"amount": "3"})
    assert warehouses[1]["warehouse"].saldo == 4

    response = client.post("/warehouses/1/take", data={"amount": "8"})

    assert response.status_code == 302
    assert warehouses[1]["warehouse"].saldo == 0


@pytest.mark.parametrize("action", ["add", "take"])
def test_non_numeric_stock_amount_is_rejected(client, action):
    create_warehouse(client)
    client.post("/warehouses/1/add", data={"amount": "5"})

    response = client.post(
        f"/warehouses/1/{action}", data={"amount": "not-a-number"}
    )

    assert response.status_code == 400
    assert b"role=\"alert\"" in response.data
    assert warehouses[1]["warehouse"].saldo == 5


@pytest.mark.parametrize("action", ["add", "take"])
def test_stock_changes_only_target_warehouse(client, action):
    create_warehouse(client, "First")
    create_warehouse(client, "Second")
    client.post("/warehouses/1/add", data={"amount": "5"})
    client.post("/warehouses/2/add", data={"amount": "5"})

    response = client.post(f"/warehouses/1/{action}", data={"amount": "2"})

    assert response.status_code == 302
    assert warehouses[1]["warehouse"].saldo == (7 if action == "add" else 3)
    assert warehouses[2]["warehouse"].saldo == 5


@pytest.mark.parametrize("action", ["add", "take"])
def test_stock_action_for_unknown_warehouse_returns_404(client, action):
    response = client.post(f"/warehouses/99/{action}", data={"amount": "1"})

    assert response.status_code == 404


def test_negative_stock_amounts_do_not_change_balance(client):
    create_warehouse(client)
    client.post("/warehouses/1/add", data={"amount": "5"})

    client.post("/warehouses/1/add", data={"amount": "-2"})
    client.post("/warehouses/1/take", data={"amount": "-2"})

    assert warehouses[1]["warehouse"].saldo == 5
