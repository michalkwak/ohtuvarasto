import pytest

from app import app, warehouses


@pytest.fixture
def client():
    warehouses.clear()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client
    warehouses.clear()


def create_warehouse(client, name="Main", volume="10"):
    return client.post("/warehouses", data={"name": name, "volume": volume})


def test_empty_warehouse_list(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"No warehouses yet" in response.data


def test_creating_warehouse_shows_zero_balance(client):
    response = create_warehouse(client)

    assert response.status_code == 302
    page = client.get("/")
    assert b"Main" in page.data
    assert b"Balance: 0" in page.data


def test_multiple_warehouses_are_listed(client):
    create_warehouse(client, "Main", "10")
    create_warehouse(client, "Reserve", "20")

    page = client.get("/")
    assert b"Main" in page.data
    assert b"Reserve" in page.data


@pytest.mark.parametrize(
    ("name", "volume"),
    [("", "10"), ("Main", "not a number"), ("Main", "0"), ("Main", "-1")],
)
def test_invalid_warehouse_is_rejected(client, name, volume):
    response = create_warehouse(client, name, volume)

    assert response.status_code == 400
    assert not warehouses
    assert b"required" in response.data or b"number" in response.data


def test_addition_caps_balance_at_volume(client):
    create_warehouse(client)
    warehouse_id = next(iter(warehouses))

    client.post(f"/warehouses/{warehouse_id}/add", data={"amount": "6"})
    client.post(f"/warehouses/{warehouse_id}/add", data={"amount": "8"})

    assert warehouses[warehouse_id]["warehouse"].saldo == 10


def test_taking_goods_decreases_balance_and_can_empty_warehouse(client):
    create_warehouse(client)
    warehouse_id = next(iter(warehouses))
    client.post(f"/warehouses/{warehouse_id}/add", data={"amount": "8"})

    client.post(f"/warehouses/{warehouse_id}/take", data={"amount": "3"})
    assert warehouses[warehouse_id]["warehouse"].saldo == 5

    client.post(f"/warehouses/{warehouse_id}/take", data={"amount": "10"})
    assert warehouses[warehouse_id]["warehouse"].saldo == 0


@pytest.mark.parametrize("operation", ["add", "take"])
def test_non_numeric_amount_is_rejected_without_changing_balance(client, operation):
    create_warehouse(client)
    warehouse_id = next(iter(warehouses))
    warehouse = warehouses[warehouse_id]["warehouse"]
    warehouse.lisaa_varastoon(4)

    response = client.post(
        f"/warehouses/{warehouse_id}/{operation}", data={"amount": "invalid"}
    )

    assert response.status_code == 400
    assert b"Amount must be a number" in response.data
    assert warehouse.saldo == 4


@pytest.mark.parametrize("operation", ["add", "take"])
def test_stock_operation_only_affects_target_warehouse(client, operation):
    create_warehouse(client, "Main", "10")
    create_warehouse(client, "Reserve", "10")
    first_id, second_id = warehouses
    warehouses[first_id]["warehouse"].lisaa_varastoon(5)
    warehouses[second_id]["warehouse"].lisaa_varastoon(5)

    client.post(
        f"/warehouses/{first_id}/{operation}", data={"amount": "2"}
    )

    assert warehouses[first_id]["warehouse"].saldo == (
        7 if operation == "add" else 3
    )
    assert warehouses[second_id]["warehouse"].saldo == 5


@pytest.mark.parametrize("operation", ["add", "take"])
def test_stock_operation_for_unknown_warehouse_returns_404(client, operation):
    response = client.post(
        f"/warehouses/999/{operation}", data={"amount": "2"}
    )

    assert response.status_code == 404
