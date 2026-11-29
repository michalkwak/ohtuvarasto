import pytest

from app import app, warehouses


@pytest.fixture
def client():
    warehouses.clear()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client
    warehouses.clear()


def create_warehouse(client, name="Test warehouse", volume="10"):
    return client.post(
        "/warehouses",
        data={"name": name, "volume": volume},
        follow_redirects=True,
    )


def test_index_shows_empty_message(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"No warehouses yet." in response.data


def test_create_warehouse_lists_balance_and_capacity(client):
    response = create_warehouse(client)

    assert response.status_code == 200
    assert b"Test warehouse" in response.data
    assert b"Volume: 10.0" in response.data
    assert b"Balance: 0" in response.data
    assert b"Free space: 10.0" in response.data


def test_two_warehouses_are_listed(client):
    create_warehouse(client, "First", "10")
    response = create_warehouse(client, "Second", "20")

    assert b"First" in response.data
    assert b"Second" in response.data
    assert len(warehouses) == 2


@pytest.mark.parametrize(
    ("name", "volume"),
    [
        ("", "10"),
        ("   ", "10"),
        ("Warehouse", "not a number"),
        ("Warehouse", "0"),
        ("Warehouse", "-1"),
    ],
)
def test_invalid_warehouse_is_rejected(client, name, volume):
    response = create_warehouse(client, name, volume)

    assert response.status_code == 400
    assert b"role=\"alert\"" in response.data
    assert not warehouses


def test_add_goods_caps_balance_at_volume(client):
    create_warehouse(client)
    response = client.post("/warehouses/1/add", data={"amount": "4"})

    assert response.status_code == 302
    assert warehouses[1][1].saldo == 4

    client.post("/warehouses/1/add", data={"amount": "20"})

    assert warehouses[1][1].saldo == 10


def test_take_goods_cannot_reduce_balance_below_zero(client):
    create_warehouse(client)
    client.post("/warehouses/1/add", data={"amount": "8"})
    client.post("/warehouses/1/take", data={"amount": "3"})

    assert warehouses[1][1].saldo == 5

    response = client.post("/warehouses/1/take", data={"amount": "20"})

    assert response.status_code == 302
    assert warehouses[1][1].saldo == 0


@pytest.mark.parametrize("operation", ["add", "take"])
def test_negative_amount_does_not_change_balance(client, operation):
    create_warehouse(client)
    client.post("/warehouses/1/add", data={"amount": "5"})
    response = client.post(
        f"/warehouses/1/{operation}",
        data={"amount": "-2"},
    )

    assert response.status_code == 400
    assert b"Amount cannot be negative." in response.data
    assert warehouses[1][1].saldo == 5


@pytest.mark.parametrize("operation", ["add", "take"])
def test_non_numeric_amount_does_not_change_balance(client, operation):
    create_warehouse(client)
    client.post("/warehouses/1/add", data={"amount": "5"})
    response = client.post(
        f"/warehouses/1/{operation}",
        data={"amount": "not a number"},
    )

    assert response.status_code == 400
    assert b"Amount must be a number." in response.data
    assert warehouses[1][1].saldo == 5


@pytest.mark.parametrize("operation", ["add", "take"])
def test_operation_only_changes_target_warehouse(client, operation):
    create_warehouse(client, "First")
    create_warehouse(client, "Second")
    client.post("/warehouses/2/add", data={"amount": "5"})
    response = client.post(f"/warehouses/1/{operation}", data={"amount": "3"})

    assert response.status_code == 302
    assert warehouses[1][1].saldo == (3 if operation == "add" else 0)
    assert warehouses[2][1].saldo == 5


@pytest.mark.parametrize("operation", ["add", "take"])
def test_operation_on_missing_warehouse_returns_404(client, operation):
    response = client.post(f"/warehouses/999/{operation}", data={"amount": "1"})

    assert response.status_code == 404
