import os
import time
import psycopg2
import psycopg2.extras
from flask import Flask, jsonify, request

app = Flask(__name__)
app.json.ensure_ascii = False

DB_CONFIG = dict(
    host=os.environ.get("DB_HOST", "catalogue-db"),
    port=os.environ.get("DB_PORT", "5432"),
    dbname=os.environ.get("DB_NAME", "catalogue"),
    user=os.environ.get("DB_USER", "pme"),
    password=os.environ.get("DB_PASSWORD", "pme_password"),
)


def get_db():
    return psycopg2.connect(**DB_CONFIG)


def query(sql, params=(), fetch="all"):
    conn = get_db()
    try:
        with conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            if fetch == "all":
                return cur.fetchall()
            if fetch == "one":
                return cur.fetchone()
    finally:
        conn.close()


def init_db():
    # PostgreSQL peut mettre quelques secondes à démarrer : on réessaie
    for attempt in range(15):
        try:
            query(
                "CREATE TABLE IF NOT EXISTS products ("
                "id SERIAL PRIMARY KEY, "
                "name TEXT NOT NULL, price DOUBLE PRECISION NOT NULL, stock INTEGER NOT NULL)",
                fetch=None,
            )
            count = query("SELECT COUNT(*) AS n FROM products", fetch="one")["n"]
            if count == 0:
                for name, price, stock in [
                    ("Savon à l'huile d'olive", 8.5, 100),
                    ("Huile essentielle de lavande", 25.0, 50),
                    ("Crème de jour au karité", 32.0, 30),
                ]:
                    query(
                        "INSERT INTO products (name, price, stock) VALUES (%s, %s, %s)",
                        (name, price, stock),
                        fetch=None,
                    )
            print("Base PostgreSQL prête", flush=True)
            return
        except psycopg2.OperationalError as e:
            print(f"Base indisponible (essai {attempt + 1}/15) : {e}", flush=True)
            time.sleep(2)
    raise RuntimeError("Impossible de se connecter à PostgreSQL")


@app.route("/products", methods=["GET"])
def list_products():
    return jsonify(query("SELECT * FROM products ORDER BY id"))


@app.route("/products/<int:product_id>", methods=["GET"])
def get_product(product_id):
    row = query("SELECT * FROM products WHERE id = %s", (product_id,), fetch="one")
    if row is None:
        return jsonify(error="Produit introuvable"), 404
    return jsonify(row)


@app.route("/products", methods=["POST"])
def add_product():
    data = request.get_json()
    row = query(
        "INSERT INTO products (name, price, stock) VALUES (%s, %s, %s) RETURNING id",
        (data["name"], data["price"], data["stock"]),
        fetch="one",
    )
    return jsonify(id=row["id"], message="Produit ajouté"), 201


@app.route("/products/<int:product_id>/reserve", methods=["POST"])
def reserve_stock(product_id):
    qty = request.get_json().get("quantity", 1)
    row = query(
        "UPDATE products SET stock = stock - %s WHERE id = %s AND stock >= %s RETURNING stock",
        (qty, product_id, qty),
        fetch="one",
    )
    if row is None:
        return jsonify(error="Stock insuffisant"), 409
    return jsonify(stock=row["stock"])


@app.route("/products/<int:product_id>/release", methods=["POST"])
def release_stock(product_id):
    qty = request.get_json().get("quantity", 1)
    row = query(
        "UPDATE products SET stock = stock + %s WHERE id = %s RETURNING stock",
        (qty, product_id),
        fetch="one",
    )
    if row is None:
        return jsonify(error="Produit introuvable"), 404
    return jsonify(stock=row["stock"])

@app.route("/health")
def health():
    return jsonify(status="ok")


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
