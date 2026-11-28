import os
import sqlite3
import requests
from flask import Flask, jsonify, request

app = Flask(__name__)
app.json.ensure_ascii = False
os.makedirs("/data", exist_ok=True)
DB = "/data/commandes.db"

CATALOGUE_URL = os.environ.get("CATALOGUE_URL", "http://catalogue:5000")
NOTIFICATIONS_URL = os.environ.get("NOTIFICATIONS_URL", "http://notifications:5000")


def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute(
        "CREATE TABLE IF NOT EXISTS orders ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "product_id INTEGER NOT NULL, product_name TEXT NOT NULL, "
        "quantity INTEGER NOT NULL, total REAL NOT NULL, customer_email TEXT NOT NULL)"
    )
    conn.commit()
    conn.close()


@app.route("/orders", methods=["POST"])
def create_order():
    data = request.get_json()

    # 1) Appel au service Catalogue
    try:
        resp = requests.get(f"{CATALOGUE_URL}/products/{data['product_id']}", timeout=5)
    except requests.RequestException:
        return jsonify(error="Service Catalogue indisponible"), 503
    if resp.status_code != 200:
        return jsonify(error="Produit introuvable"), 404
    product = resp.json()

    total = product["price"] * data["quantity"]

    # 2) Enregistrement de la commande
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO orders (product_id, product_name, quantity, total, customer_email) "
        "VALUES (?, ?, ?, ?, ?)",
        (product["id"], product["name"], data["quantity"], total, data["customer_email"]),
    )
    conn.commit()
    order_id = cur.lastrowid
    conn.close()

    # 3) Appel au service Notifications
    try:
        requests.post(
            f"{NOTIFICATIONS_URL}/notify",
            json={
                "recipient": data["customer_email"],
                "message": f"Commande n°{order_id} confirmée : {data['quantity']} x {product['name']} = {total} TND",
            },
            timeout=5,
        )
        notified = True
    except requests.RequestException:
        notified = False

    return jsonify(order_id=order_id, total=total, notification_envoyee=notified), 201


@app.route("/orders", methods=["GET"])
def list_orders():
    conn = get_db()
    rows = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/health")
def health():
    return jsonify(status="ok")


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
