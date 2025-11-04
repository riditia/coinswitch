# app/shared/webhook_handler.py
import os
import time
import uuid
import hashlib
from flask import jsonify, request
from app.shared import logger_service 
# from app.shared.telegram_service import send_telegram_message
from flask import current_app

# In-memory idempotency keys (short TTL, can migrate to Redis)
_RECENT_KEYS = {}
_RECENT_TTL_SECONDS = 120


def _purge_expired_recent_keys():
    now = time.time()
    expired = [k for k, ts in _RECENT_KEYS.items() if now - ts > _RECENT_TTL_SECONDS]
    for k in expired:
        _RECENT_KEYS.pop(k, None)

def _purge_expired_keys():
    now = time.time()
    expired = [k for k, ts in _RECENT_KEYS.items() if now - ts > _RECENT_TTL_SECONDS]
    for k in expired:
        _RECENT_KEYS.pop(k, None)

def _now_iso():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()

def _client_ip():
    return request.headers.get("X-Forwarded-For", request.remote_addr or "")

def _derive_idempotency_key(symbol, transactionType, qty, price, received_at):
    price_rounded = f"{price:.2f}"
    minute_bucket = received_at[:16]
    raw = f"{symbol.lower()}|{transactionType}|{qty}|{price_rounded}|{minute_bucket}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def _validate_and_coerce_payload(payload):
    required = ["symbol", "transactionType", "quantity", "price"]
    missing = [f for f in required if f not in payload]
    if missing:
        return None, f"Missing fields in received webhook: {', '.join(missing)}"

    symbol = str(payload.get("symbol")).strip()
    transactionType = str(payload.get("transactionType")).strip().upper()
    if transactionType not in ("BUY", "SELL"):
        return None, "BUY or SELL not mentioned in transactionType"

    try:
        quantity = float(payload.get("quantity"))
        price = float(payload.get("price"))
    except Exception:
        return None, "Quantity must be integer and Price must be number"

    if quantity <= 0 or price <= 0:
        return None, "Quantity and Price must be > 0"

    return {
        "symbol": symbol,
        "transactionType": transactionType,
        "quantity": quantity,
        "price": price
    }, None

# Used to validate incoming post requests of webhook
def _validate_secret(payload: dict) -> bool:
    expected = current_app.config["WEBHOOK_SECRET"]
    return bool(expected) and payload.get("secret") == expected

def handle_webhook(data, source, signal_processor, broker_module, secret_env="WEBHOOK_SECRET"):
    # Step 1: Validate data
    if not data:
        return jsonify({"error": "Invalid data"}), 400

    # Step 2: Verify secret
    expected_secret = os.getenv(secret_env)
    if data.get("secret") != expected_secret:
        return jsonify({"error": "Alert password mismatch"}), 403

    # Step 3: Process signal → broker payload
    try:
        cleaned_payload = signal_processor.process(data)
        # return("Cleaned Payload:", cleaned_payload)
    except Exception as e:
        return jsonify({"error": f"Signal processing failed: {e}"}), 400

    received_at = _now_iso()
    correlationId = str(uuid.uuid4())
    idem_key = _derive_idempotency_key(
        cleaned_payload["symbol"], cleaned_payload["transactionType"],
        cleaned_payload["quantity"], cleaned_payload["price"], received_at
    )

    # Step 4: Replay defense
    _purge_expired_keys()
    if idem_key in _RECENT_KEYS:
        return jsonify({"message": "Duplicate alert ignored"}), 200
    _RECENT_KEYS[idem_key] = time.time()

    # Step 5: Enrich payload
    enriched = {
        **cleaned_payload,
        "received_at": received_at,
        "client_ip": _client_ip(),
        "correlationId": correlationId,
        "idempotencyKey": idem_key
    }

    # Step 6: Log webhook
    try:
        logger_service.log_webhook_event(source, enriched)
    except Exception:
        pass

    # Step 7: Send Telegram alert
    try:
        msg = (
            f"📈 <b>{source.capitalize()} Trade Alert</b>\n\n"
            f"Symbol: {enriched['symbol']}\n"
            f"Price: {enriched['price']}\n"
            f"transactionType: {enriched['transactionType']}\n"
            f"Quantity: {enriched['quantity']}"
        )
        # send_telegram_message(source, msg)
    except Exception:
        pass

    # Step 8: Send to broker
    try:
        broker_response = broker_module.place_order(enriched)
        logger_service.log_broker_response(source, broker_response)
        return jsonify({"broker_response": broker_response}), 200
    except Exception as e:
        logger_service.log_broker_response(source, {"status": "failure", "error_message": str(e), "correlation_id": correlationId})
        return jsonify({"error": f"Broker order failed: {e}"}), 500

def _within_timestamp_skew(ts_header: str, skew_seconds: int = 60) -> bool:
    # Optional: if TradingView template includes X-Timestamp header value
    if not ts_header:
        return True  # tolerate if not yet added
    try:
        now = int(time.time())
        sent = int(ts_header)
        return abs(now - sent) <= skew_seconds
    except Exception:
        return False