# Helper methods required for miscellaneous tasks

import csv
import os
from datetime import datetime
import pytz
from urllib.parse import urlparse, urlencode
import urllib
from cryptography.hazmat.primitives.asymmetric import ed25519
from flask import current_app

# Timezone is set
def _get_now_ist():
    ist = pytz.timezone("Asia/Kolkata")
    return datetime.now(ist)  # timezone-aware [web:29]


# ========== Daily Logs ==========
LOG_DIR = current_app.config["LOG_DIR"] # Try to read LOG_DIR from .env
if not LOG_DIR or not os.path.isdir(LOG_DIR):
    print("⚠️ LOG_DIR not set or invalid, using default './logs'") # Fallback
    LOG_DIR = os.path.join(os.getcwd(), "logs")
os.makedirs(LOG_DIR, exist_ok=True)   # ensure base exists


def _csv_paths(now_local):
    month_dir = _ensure_month_dir(now_local)
    day = now_local.strftime("%Y-%m-%d")
    webhook_csv = os.path.join(month_dir, f"webhook_{day}.csv")
    trade_csv   = os.path.join(month_dir, f"trade_status_{day}.csv")
    return webhook_csv, trade_csv


def _ensure_month_dir(now_local):
    """Ensure month-wise folder exists inside LOG_DIR"""
    month_folder = now_local.strftime("%b_%y")  # e.g., Sep_25
    month_dir = os.path.join(LOG_DIR, month_folder)
    os.makedirs(month_dir, exist_ok=True)
    return month_dir


def _append_dict_to_csv(csv_file: str, row: dict):
    os.makedirs(os.path.dirname(csv_file), exist_ok=True)
    file_exists = os.path.isfile(csv_file)

    existing_headers = []
    if file_exists:
        with open(csv_file, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            existing_headers = reader.fieldnames or []

    headers = list(dict.fromkeys(["timestamp"] + existing_headers + list(row.keys())))
    rewrite = (not file_exists) or (headers != existing_headers)

    if rewrite:
        old_rows = []
        if file_exists:
            with open(csv_file, "r", newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                old_rows = list(reader)

        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            if old_rows:
                writer.writerows(old_rows)
            writer.writerow(row)
    else:
        with open(csv_file, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writerow(row)


def log_to_csv(data: dict):
    now_local = _get_now_ist()  # must return datetime
    webhook_csv, _ = _csv_paths(now_local)
    timestamp_str = now_local.strftime("%Y-%m-%d %H:%M:%S")
    data_with_time = {"timestamp": timestamp_str, **data}
    _append_dict_to_csv(webhook_csv, data_with_time)
 
