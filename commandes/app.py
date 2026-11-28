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
    # Ajout de la colonne status si elle n'existe pas encore
    columns = [c["name"] for c in conn.execute("PRAGMA table_info(orders)").fetchall()]
    if "status" not in columns:
        conn.execute("ALTER TABLE orders ADD COLUMN status TEXT NOT NULL DEFAULT 'confirmée'")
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
    # Reservation du stock dans le Catalogue
    try:
        r = requests.post(
            f"{CATALOGUE_URL}/products/{product['id']}/reserve",
            json={"quantity": data["quantity"]},
            timeout=5,
        )
    except requests.RequestException:
        return jsonify(error="Service Catalogue indisponible"), 503
    if r.status_code == 409:
        return jsonify(error="Stock insuffisant"), 409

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

@app.route("/orders/<int:order_id>/cancel", methods=["PUT"])
def cancel_order(order_id):
    conn = get_db()
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        conn.close()
        return jsonify(error="Commande introuvable"), 404
    if order["status"] == "annulée":
        conn.close()
        return jsonify(error="Commande déjà annulée"), 409
    conn.execute("UPDATE orders SET status = 'annulée' WHERE id = ?", (order_id,))
    conn.commit()
    conn.close()

    # Remise en stock
    try:
        requests.post(
            f"{CATALOGUE_URL}/products/{order['product_id']}/release",
            json={"quantity": order["quantity"]},
            timeout=5,
        )
    except requests.RequestException:
        pass

    # Notification d'annulation
    try:
        requests.post(
            f"{NOTIFICATIONS_URL}/notify",
            json={
                "recipient": order["customer_email"],
                "message": f"Commande n°{order_id} annulée : {order['quantity']} x {order['product_name']}",
            },
            timeout=5,
        )
        notified = True
    except requests.RequestException:
        notified = False

    return jsonify(order_id=order_id, status="annulée", notification_envoyee=notified)

@app.route("/health")
def health():
    return jsonify(status="ok")


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
