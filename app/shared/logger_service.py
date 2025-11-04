# app/shared/logger_service.py
# Unified logging service for both Crypto and Equity apps

import os
from datetime import datetime
from app.shared.csv_utils import append_dict_to_csv

BASE_LOG_DIR = os.path.join(os.path.dirname(__file__), "..", "logs")

def _get_month_folder():
    """Return month folder name like 'Sep_25'."""
    now = datetime.now()
    return now.strftime("%b_%y")  # e.g., Sep_25


def _get_daily_filename(prefix: str):
    """Return daily filename: tradesignal_log_ddmmyyyy.csv"""
    now = datetime.now()
    date_str = now.strftime("%d%m%Y")
    return f"{prefix}_log_{date_str}.csv"


def log_webhook_event(module: str, event: dict):
    """Log TradingView alert to CSV."""
    month_folder = _get_month_folder()
    folder_path = os.path.join(BASE_LOG_DIR, module, month_folder)
    os.makedirs(folder_path, exist_ok=True)

    filename = _get_daily_filename("recd_webhook")
    file_path = os.path.join(folder_path, filename)
    append_dict_to_csv(file_path, {**event, "timestamp": datetime.now().isoformat()})


def log_broker_response(module: str, response: dict):
    """Log broker API response to CSV."""
    month_folder = _get_month_folder()
    folder_path = os.path.join(BASE_LOG_DIR, module, month_folder)
    os.makedirs(folder_path, exist_ok=True)

    filename = _get_daily_filename("broker")
    file_path = os.path.join(folder_path, filename)
    append_dict_to_csv(file_path, {**response, "timestamp": datetime.now().isoformat()})


def log_telegram_message(module: str, message: str):
    """Log outgoing Telegram messages to CSV."""
    from datetime import datetime

    month_folder = _get_month_folder()
    folder_path = os.path.join(BASE_LOG_DIR, module, month_folder)
    os.makedirs(folder_path, exist_ok=True)

    filename = _get_daily_filename("telegram")
    file_path = os.path.join(folder_path, filename)

    row = {
        "timestamp": datetime.now().isoformat(),
        "module": module,
        "message": message
    }

    append_dict_to_csv(file_path, row)


def setup_logging(app=None):
    """
    Optional Flask logger setup.
    Redirects Flask logs to a shared rotating file for each module.
    """
    import logging
    from logging.handlers import RotatingFileHandler

    logs_dir = os.path.join(BASE_LOG_DIR, "flask")
    os.makedirs(logs_dir, exist_ok=True)

    handler = RotatingFileHandler(
        os.path.join(logs_dir, "flask_app.log"), maxBytes=5_000_000, backupCount=5
    )
    handler.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s", "%Y-%m-%d %H:%M:%S"
    )
    handler.setFormatter(formatter)

    if app:
        app.logger.addHandler(handler)
        app.logger.setLevel(logging.INFO)
    else:
        root_logger = logging.getLogger()
        root_logger.addHandler(handler)
        root_logger.setLevel(logging.INFO)


