import math

from flask import Flask, abort, redirect, render_template, request, url_for

from varasto import Varasto

app = Flask(__name__)
warehouses: dict[int, tuple[str, Varasto]] = {}


def _render_error(message):
    return render_template(
        "index.html",
        warehouses=warehouses.items(),
        error=message,
    ), 400


def _parse_amount(value):
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return None

    if not math.isfinite(amount):
        return None
    return amount


@app.get("/")
def index():
    return render_template(
        "index.html",
        warehouses=warehouses.items(),
        error=None,
    )


@app.post("/warehouses")
def create_warehouse():
    name = request.form.get("name", "").strip()
    volume = _parse_amount(request.form.get("volume"))

    if not name:
        return _render_error("Warehouse name is required.")
    if volume is None or volume <= 0:
        return _render_error("Volume must be a number greater than zero.")

    warehouse_id = max(warehouses, default=0) + 1
    warehouses[warehouse_id] = (name, Varasto(volume))
    return redirect(url_for("index"))


def _get_warehouse(warehouse_id):
    warehouse = warehouses.get(warehouse_id)
    if warehouse is None:
        abort(404)
    return warehouse


@app.post("/warehouses/<int:warehouse_id>/add")
def add_goods(warehouse_id):
    _, warehouse = _get_warehouse(warehouse_id)
    amount = _parse_amount(request.form.get("amount"))
    if amount is None:
        return _render_error("Amount must be a number.")
    if amount < 0:
        return _render_error("Amount cannot be negative.")

    warehouse.lisaa_varastoon(amount)
    return redirect(url_for("index"))


@app.post("/warehouses/<int:warehouse_id>/take")
def take_goods(warehouse_id):
    _, warehouse = _get_warehouse(warehouse_id)
    amount = _parse_amount(request.form.get("amount"))
    if amount is None:
        return _render_error("Amount must be a number.")
    if amount < 0:
        return _render_error("Amount cannot be negative.")

    warehouse.ota_varastosta(amount)
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run()
