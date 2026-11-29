import math

from flask import Flask, abort, redirect, render_template, request, url_for

from varasto import Varasto


app = Flask(__name__)
warehouses = {}


def parse_number(field):
    try:
        value = float(request.form.get(field, ""))
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def render_error(message):
    return render_template(
        "index.html",
        warehouses=warehouses.values(),
        error=message,
    ), 400


@app.get("/")
def index():
    return render_template("index.html", warehouses=warehouses.values())


@app.post("/warehouses")
def create_warehouse():
    name = request.form.get("name", "").strip()
    volume = parse_number("volume")

    if not name or volume is None or volume <= 0:
        return render_error("Enter a name and a volume greater than zero.")

    warehouse_id = len(warehouses) + 1
    warehouses[warehouse_id] = {
        "id": warehouse_id,
        "name": name,
        "warehouse": Varasto(volume),
    }
    return redirect(url_for("index"))


def update_stock(warehouse_id, action):
    item = warehouses.get(warehouse_id)
    if item is None:
        abort(404)

    amount = parse_number("amount")
    if amount is None:
        return render_error("Amount must be a number.")

    if action == "add":
        item["warehouse"].lisaa_varastoon(amount)
    else:
        item["warehouse"].ota_varastosta(amount)
    return redirect(url_for("index"))


@app.post("/warehouses/<int:warehouse_id>/add")
def add_stock(warehouse_id):
    return update_stock(warehouse_id, "add")


@app.post("/warehouses/<int:warehouse_id>/take")
def take_stock(warehouse_id):
    return update_stock(warehouse_id, "take")


if __name__ == "__main__":
    app.run()
