from flask import Blueprint, render_template, jsonify
from datetime import datetime


home_bp = Blueprint("home", __name__)
home_bp = Blueprint("dashboard", __name__)

@home_bp.route("/")
def index():
    return render_template("home.html")

@home_bp.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

@home_bp.route("/api/summary")
def get_summary():
    try:

        return jsonify({
            "server_status": "UP ✅",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "webhooks": 12,
            "telegram": 4
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500
