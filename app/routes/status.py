from flask import Blueprint, jsonify
from app.services.log_service import get_today_log_summary

status_bp = Blueprint('status', __name__)

@status_bp.route('/api/log-summary')
def log_summary():
    summary = get_today_log_summary()
    return jsonify(summary)
