# app/utils/validation.py
# Contains functions for validating incoming webhooks and generating signatures

import hmac
import hashlib
from flask import current_app

def verify_webhook_signature(payload: str, signature: str, timestamp: str) -> bool:
    """
    Verifies the HMAC-SHA256 signature to ensure webhook authenticity.
    
    """
    secret = current_app.config["WEBHOOK_SECRET"]
    if not secret:
        raise ValueError("WEBHOOK_SECRET is not set in environment")
    
    message = f"{timestamp}.{payload}"
    computed_hmac = hmac.new(
        key=secret.encode(),
        msg=message.encode(),
        digestmod=hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(computed_hmac, signature)
