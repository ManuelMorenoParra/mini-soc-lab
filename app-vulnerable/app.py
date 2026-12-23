import logging
import sqlite3
import os
from flask import Flask, request, jsonify

app = Flask(__name__)

os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename="logs/security.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

def init_db():
    conn = sqlite3.connect("lab.db")
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT, password TEXT)")
    c.execute("DELETE FROM users")
    c.execute("INSERT INTO users (username, password) VALUES ('admin', 'SuperSecret123')")
    conn.commit()
    conn.close()

@app.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    user = data.get("username", "")
    pwd = data.get("password", "")
    ip = request.remote_addr

    # VULNERABLE A PROPÓSITO (SQL Injection) - solo para laboratorio local
    conn = sqlite3.connect("lab.db")
    c = conn.cursor()
    query = f"SELECT * FROM users WHERE username = '{user}' AND password = '{pwd}'"
    c.execute(query)
    result = c.fetchone()
    conn.close()

    if result:
        logging.info(f"LOGIN_SUCCESS user={user} ip={ip}")
        return jsonify({"status": "ok", "message": f"Bienvenido {result[1]}"}), 200
    else:
        logging.warning(f"LOGIN_FAILED user={user} ip={ip}")
        return jsonify({"status": "error", "message": "Credenciales inválidas"}), 401

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)