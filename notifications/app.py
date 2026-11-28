import os
import sqlite3
from datetime import datetime
from flask import Flask, jsonify, request

app = Flask(__name__)
app.json.ensure_ascii = False
os.makedirs("/data", exist_ok=True)
DB = "/data/notifications.db"


def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute(
        "CREATE TABLE IF NOT EXISTS notifications ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "recipient TEXT NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL)"
    )
    conn.commit()
    conn.close()


@app.route("/notify", methods=["POST"])
def notify():
    data = request.get_json()
    conn = get_db()
    conn.execute(
        "INSERT INTO notifications (recipient, message, created_at) VALUES (?, ?, ?)",
        (data["recipient"], data["message"], datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    conn.close()
    print(f"Notification envoyée à {data['recipient']} : {data['message']}", flush=True)
    return jsonify(status="envoyée"), 201


@app.route("/notifications", methods=["GET"])
def list_notifications():
    conn = get_db()
    rows = conn.execute("SELECT * FROM notifications ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/health")
def health():
    return jsonify(status="ok")


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
