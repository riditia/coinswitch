# app/shared/telegram_service.py

import requests
import time
import threading
import queue
from flask import current_app
from app.shared.logger_service import log_telegram_message
import logging

_RETRY_QUEUE = queue.Queue()
_RETRY_INTERVAL = 5  # seconds
_MAX_RETRIES = 2

_app_instance = None  # will hold Flask app reference


def init_telegram_service(app):
    """
    Call this once from create_app() in app/__init__.py
    to provide Flask app context to the background worker.
    """
    global _app_instance
    _app_instance = app
    thread = threading.Thread(target=_telegram_worker, daemon=True)
    thread.start()


def _telegram_worker():
    """Background worker that retries failed Telegram sends."""
    global _app_instance

    # Wait until app context is available
    while _app_instance is None:
        time.sleep(1)

    with _app_instance.app_context():
        while True:
            try:
                module, message, attempts = _RETRY_QUEUE.get()
                if attempts > _MAX_RETRIES:
                    _RETRY_QUEUE.task_done()
                    continue

                success = _send_message_once(module, message)

                if not success:
                    time.sleep(_RETRY_INTERVAL)
                    _RETRY_QUEUE.put((module, message, attempts + 1))
                _RETRY_QUEUE.task_done()

            except Exception as e:
                logging.error(f"[TelegramWorker] Error: {e}")
                time.sleep(5)


def _send_message_once(module: str, message: str) -> bool:
    """Attempt to send Telegram message once."""
    TELEGRAM_BOT_TOKEN = current_app.config.get("TELEGRAM_BOT_TOKEN")
    TELEGRAM_CHAT_ID = current_app.config.get("TELEGRAM_CHAT_ID")

    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        logging.critical("[Telegram] Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID in config.")
        return False

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"}

    try:
        response = requests.post(url, data=payload, timeout=10)
        if response.status_code == 200:
            log_telegram_message(module, message)
            return True
        else:
            logging.error(f"[Telegram] HTTP {response.status_code}: {response.text}")
            return False
    except requests.exceptions.RequestException as e:
        logging.error(f"[Telegram] Network error: {e}")
        return False
    except Exception as e:
        logging.exception(f"[Telegram] Unexpected error: {e}")
        return False


def send_telegram_message(module: str, message: str):
    """Sends a Telegram message safely with async retry queue."""
    try:
        if not _send_message_once(module, message):
            _RETRY_QUEUE.put((module, message, 1))
    except Exception as e:
        logging.exception(f"[Telegram] Unexpected error: {e}")
