import os
import sqlite3
from flask import Flask, jsonify, request

app = Flask(__name__)
app.json.ensure_ascii = False
os.makedirs("/data", exist_ok=True)
DB = "/data/catalogue.db"


def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute(
        "CREATE TABLE IF NOT EXISTS products ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "name TEXT NOT NULL, price REAL NOT NULL, stock INTEGER NOT NULL)"
    )
    if conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO products (name, price, stock) VALUES (?, ?, ?)",
            [
                ("Savon à l'huile d'olive", 8.5, 100),
                ("Huile essentielle de lavande", 25.0, 50),
                ("Crème de jour au karité", 32.0, 30),
            ],
        )
    conn.commit()
    conn.close()


@app.route("/products", methods=["GET"])
def list_products():
    conn = get_db()
    rows = conn.execute("SELECT * FROM products").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/products/<int:product_id>", methods=["GET"])
def get_product(product_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    conn.close()
    if row is None:
        return jsonify(error="Produit introuvable"), 404
    return jsonify(dict(row))


@app.route("/products", methods=["POST"])
def add_product():
    data = request.get_json()
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO products (name, price, stock) VALUES (?, ?, ?)",
        (data["name"], data["price"], data["stock"]),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return jsonify(id=new_id, message="Produit ajouté"), 201


@app.route("/health")
def health():
    return jsonify(status="ok")


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
