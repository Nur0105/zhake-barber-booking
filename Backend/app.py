import os
import sqlite3
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "bookings_v2.db")

PROJECT_DIR = os.path.abspath(os.path.join(BASE_DIR, ".."))
FRONTEND_DIR = (
    os.path.join(PROJECT_DIR, "Frontend")
    if os.path.exists(os.path.join(PROJECT_DIR, "Frontend"))
    else os.path.join(PROJECT_DIR, "frontend")
)

WORK_HOURS = [
    "10:00", "11:00", "12:00", "13:00", "14:00",
    "15:00", "16:00", "17:00", "18:00", "19:00", "20:00"
]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                service TEXT NOT NULL,
                date TEXT NOT NULL,
                time TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(date, time)
            )
        """)


@app.route("/api/slots", methods=["GET"])
def get_slots():
    date = request.args.get("date", "").strip()
    if not date:
        return jsonify({"error": "Күнді таңдаңыз"}), 400

    init_db()
    with get_db() as conn:
        rows = conn.execute(
            "SELECT time FROM bookings WHERE date = ?", (date,)
        ).fetchall()

    booked_times = {row["time"] for row in rows}
    slots = [
        {"time": t, "available": t not in booked_times}
        for t in WORK_HOURS
    ]
    return jsonify({"date": date, "slots": slots})


@app.route("/api/bookings", methods=["POST"])
def create_booking():
    init_db()
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    phone = str(data.get("phone", "")).strip()
    service = str(data.get("service", "")).strip()
    date = str(data.get("date", "")).strip()
    time = str(data.get("time", "")).strip()

    if not all([name, phone, service, date, time]):
        return jsonify({"error": "Барлық өрістерді толтырыңыз"}), 400

    if time not in WORK_HOURS:
        return jsonify({"error": "Қате уақыт таңдалды"}), 400

    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO bookings (name, phone, service, date, time) VALUES (?, ?, ?, ?, ?)",
                (name, phone, service, date, time)
            )
    except sqlite3.IntegrityError:
        return jsonify({"error": "Бұл уақыт бос емес, басқа уақыт таңдаңыз"}), 409

    return jsonify({"message": "Сәтті жазылдыңыз!"}), 201


@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/<path:filename>")
def serve_static(filename):
    file_path = os.path.join(FRONTEND_DIR, filename)
    if os.path.exists(file_path):
        return send_from_directory(FRONTEND_DIR, filename)
    return jsonify({"error": "Файл табылмады"}), 404


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)