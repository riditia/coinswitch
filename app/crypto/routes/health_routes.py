# app/crypto/routes/health_routes.py

import logging
from flask import Blueprint, jsonify
from datetime import datetime
import pytz
from app.crypto.crypto_scheduler import get_crypto_service

logger = logging.getLogger(__name__)

health_bp = Blueprint('health', __name__, url_prefix='/api/health')
tz = pytz.timezone("Asia/Kolkata")


@health_bp.route('/crypto', methods=['GET'])
def crypto_health():
    """Get crypto trading service health status."""
    try:
        service = get_crypto_service()
        
        if not service:
            return jsonify({
                'status': 'not_initialized',
                'message': 'Service not yet initialized',
                'timestamp': datetime.now(tz).isoformat()
            }), 503
        
        # Check market hours
        now = datetime.now(tz).time()
        market_open = now >= datetime.strptime("06:00", "%H:%M").time() and \
                      now <= datetime.strptime("23:59", "%H:%M").time()
        
        data = {
            'status': 'running' if service.is_running else 'idle',
            'symbol': service.symbol,
            'is_running': service.is_running,
            'market_hours': market_open,
            'current_time_ist': datetime.now(tz).strftime('%H:%M:%S'),
            'statistics': {
                'signals_detected': service.signals_detected,
                'trades_executed': service.trades_executed,
                'successful_checks': service.successful_checks,
                'failed_checks': service.failed_checks,
                'current_position': service.current_position or 'NONE',
                'entry_price': service.entry_price,
                'consecutive_api_failures': service.consecutive_api_failures,
                'broker_healthy': service.broker_is_healthy
            },
            'strategy': {
                'sma_length': service.sma_length,
                'adx_threshold': service.adx_threshold,
                'adx_length': service.adx_length,
                'capital_pct': service.capital_pct
            },
            'uptime_seconds': int((datetime.now() - service.start_time).total_seconds()),
            'timestamp': datetime.now(tz).isoformat()
        }
        
        return jsonify(data), 200
    
    except Exception as e:
        logger.error(f"Error getting crypto health: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e),
            'timestamp': datetime.now(tz).isoformat()
        }), 500


@health_bp.route('/system', methods=['GET'])
def system_health():
    """Get overall system health."""
    try:
        service = get_crypto_service()
        
        return jsonify({
            'app_status': 'running',
            'crypto_service': 'running' if (service and service.is_running) else 'idle',
            'timestamp': datetime.now(tz).isoformat()
        }), 200
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500
