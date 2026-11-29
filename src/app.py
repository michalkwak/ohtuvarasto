import math

from flask import Flask, redirect, render_template, request, url_for

from varasto import Varasto

app = Flask(__name__)
warehouses = {}


def render_warehouses(error=None, status=200):
    page = render_template("index.html", warehouses=warehouses, error=error)
    return page, status


@app.route("/")
def index():
    return render_warehouses()


@app.route("/warehouses", methods=["POST"])
def create_warehouse():
    name = request.form.get("name", "").strip()
    try:
        volume = float(request.form.get("volume", ""))
    except ValueError:
        return render_warehouses(
            "Volume must be a number greater than zero.", 400
        )

    if not name or volume <= 0 or not math.isfinite(volume):
        return render_warehouses(
            "A name and a volume greater than zero are required.", 400
        )

    warehouse_id = max(warehouses, default=0) + 1
    warehouses[warehouse_id] = {"name": name, "warehouse": Varasto(volume)}
    return redirect(url_for("index"))


@app.route("/warehouses/<int:warehouse_id>/add", methods=["POST"])
def add_goods(warehouse_id):
    if warehouse_id not in warehouses:
        return "Warehouse not found", 404

    try:
        amount = float(request.form.get("amount", ""))
    except ValueError:
        return render_warehouses("Amount must be a number.", 400)

    if not math.isfinite(amount):
        return render_warehouses("Amount must be a number.", 400)

    warehouses[warehouse_id]["warehouse"].lisaa_varastoon(amount)
    return redirect(url_for("index"))


@app.route("/warehouses/<int:warehouse_id>/take", methods=["POST"])
def take_goods(warehouse_id):
    if warehouse_id not in warehouses:
        return "Warehouse not found", 404

    try:
        amount = float(request.form.get("amount", ""))
    except ValueError:
        return render_warehouses("Amount must be a number.", 400)

    if not math.isfinite(amount):
        return render_warehouses("Amount must be a number.", 400)

    warehouses[warehouse_id]["warehouse"].ota_varastosta(amount)
    return redirect(url_for("index"))
