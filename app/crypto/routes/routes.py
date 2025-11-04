# app/crypto/routes/routes.py

from flask import Blueprint, request, jsonify
from app.shared import logger_service
import app.shared.webhook_handler as webhook_handler
from app.crypto.services.tradingview_signals import CoinSwitchSignalProcessor
from app.crypto.brokers.coinswitch import CryptoBroker
from app.crypto.models import CryptoOrderLog
from app.extensions import db
import logging

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════
# BLUEPRINT DEFINITIONS
# ═══════════════════════════════════════════════════════════

crypto_bp = Blueprint("crypto", __name__, url_prefix="/crypto")


# ═══════════════════════════════════════════════════════════
# 1️⃣ WEBHOOK ENDPOINTS
# ═══════════════════════════════════════════════════════════

@crypto_bp.route("/webhook", methods=["POST", "GET"])
def post_webhook():
    """Handle TradingView webhook alerts for crypto futures trading."""
    
    broker = CryptoBroker()

    if request.method == "GET":
        return "[OK] Crypto Webhook server is working fine!", 200
    
    elif request.method == "POST":
        # Checks if JSON is valid
        try:
            payload = request.get_json(force=True, silent=False)
        except Exception:
            return jsonify({"message": "Invalid JSON, Check Trading View Alert"}), 400
        
        if not isinstance(payload, dict):
            return jsonify({"message": "Invalid Alert, Check Trading View"}), 400

        # Webhook Secret Check
        if not webhook_handler._validate_secret(payload):
            return jsonify({"message": "Unauthorized access to Endpoint."}), 403

        # Optional timestamp skew check
        if not webhook_handler._within_timestamp_skew(request.headers.get("X-Timestamp")):
            return jsonify({"message": "Stale or invalid timestamp"}), 401

        # Validate crypto payload
        cleaned, err = webhook_handler._validate_and_coerce_crypto_payload(payload)
        
        # Log invalid webhook
        if err:
            invalid_data = {
                **payload,
                "received_at": webhook_handler._now_iso(),
                "client_ip": webhook_handler._client_ip(),
                "correlationId": str(webhook_handler.uuid.uuid4()),
                "idempotencyKey": ""
            }
            try:
                logger_service.log_webhook_event("crypto/error", invalid_data)
            except Exception:
                pass
            return jsonify({"message": err}), 400
        
        received_at = webhook_handler._now_iso()
        correlationId = str(webhook_handler.uuid.uuid4())
        idem_key = webhook_handler._derive_idempotency_key(
            cleaned["symbol"],
            cleaned["transactionType"],
            cleaned["quantity"],
            cleaned.get("price", 0),
            received_at
        )

        # Replay defense
        webhook_handler._purge_expired_recent_keys()
        if idem_key in webhook_handler._RECENT_KEYS:
            return jsonify({"message": "Duplicate alert ignored"}), 200
        webhook_handler._RECENT_KEYS[idem_key] = webhook_handler.time.time()

        # Build valid payload
        valid_data = {
            "symbol": cleaned["symbol"],
            "transactionType": cleaned["transactionType"],
            "quantity": cleaned["quantity"],
            "price": cleaned.get("price"),
            "orderType": cleaned.get("orderType", "MARKET"),
            "leverage": cleaned.get("leverage", 1),
            "margin_mode": cleaned.get("margin_mode", "ISOLATED"),
            "exchange": cleaned.get("exchange", "EXCHANGE_2"),
            "reduce_only": cleaned.get("reduce_only", False),
            "received_at": received_at,
            "client_ip": webhook_handler._client_ip(),
            "correlationId": correlationId,
            "idempotencyKey": idem_key
        }

        # Log webhook event
        try:
            processed = CoinSwitchSignalProcessor().process(valid_data)
            logger_service.log_webhook_event("crypto/webhook", processed)
        except Exception:
            pass

        # Place order
        try:
            broker.place_order(valid_data)
        except Exception as e:
            try:
                logger_service.log_broker_response("crypto", {
                    "status": "FAILURE",
                    "error_message": f"exception: {e}",
                    "timestamp": webhook_handler._now_iso(),
                    "correlationId": correlationId,
                    "symbol": valid_data["symbol"],
                    "transactionType": valid_data["transactionType"],
                    "quantity": valid_data["quantity"],
                    "leverage": valid_data["leverage"]
                })
            except Exception:
                pass
            return "OK", 200

        return "OK", 200


# ═══════════════════════════════════════════════════════════
# 2️⃣ ORDER HISTORY ENDPOINTS
# ═══════════════════════════════════════════════════════════

@crypto_bp.route("/orders/latest", methods=["GET"])
def get_latest_orders():
    """Returns the 5 most recently placed crypto orders."""
    try:
        latest_orders = (
            CryptoOrderLog.query.order_by(CryptoOrderLog.created_at.desc())
            .limit(5)
            .all()
        )

        if not latest_orders:
            return jsonify({"message": "No orders found"}), 404

        orders_list = [
            {
                "order_id": order.order_id,
                "symbol": order.symbol,
                "transaction_type": order.transaction_type,
                "quantity": order.quantity,
                "price": order.price,
                "leverage": order.leverage,
                "margin_mode": order.margin_mode,
                "order_type": order.order_type,
                "status": order.status,
                "exchange": order.exchange,
                "created_at": order.created_at.isoformat(),
                "raw_response": order.raw_response,
            }
            for order in latest_orders
        ]

        return jsonify({"latest_orders": orders_list}), 200

    except Exception as e:
        db.session.rollback()
        logger.error(f"Error fetching latest orders: {e}")
        return jsonify({"error": str(e)}), 500


@crypto_bp.route("/orders/all", methods=["GET"])
def get_all_orders():
    """Get all crypto orders with optional filtering."""
    try:
        symbol = request.args.get('symbol')
        status = request.args.get('status')
        limit = min(int(request.args.get('limit', 50)), 500)

        query = CryptoOrderLog.query

        if symbol:
            query = query.filter_by(symbol=symbol)
        if status:
            query = query.filter_by(status=status)

        orders = query.order_by(CryptoOrderLog.created_at.desc()).limit(limit).all()

        orders_list = [
            {
                "order_id": order.order_id,
                "symbol": order.symbol,
                "transaction_type": order.transaction_type,
                "quantity": order.quantity,
                "price": order.price,
                "leverage": order.leverage,
                "status": order.status,
                "created_at": order.created_at.isoformat()
            }
            for order in orders
        ]

        return jsonify({
            "count": len(orders_list),
            "orders": orders_list
        }), 200

    except Exception as e:
        logger.error(f"Error fetching all orders: {e}")
        return jsonify({"error": str(e)}), 500


@crypto_bp.route("/orders/<order_id>", methods=["GET"])
def get_order_by_id(order_id):
    """Get specific order details by order_id."""
    try:
        order = CryptoOrderLog.query.filter_by(order_id=order_id).first()

        if not order:
            return jsonify({"message": "Order not found"}), 404

        order_data = {
            "order_id": order.order_id,
            "symbol": order.symbol,
            "transaction_type": order.transaction_type,
            "quantity": order.quantity,
            "price": order.price,
            "leverage": order.leverage,
            "margin_mode": order.margin_mode,
            "order_type": order.order_type,
            "status": order.status,
            "exchange": order.exchange,
            "created_at": order.created_at.isoformat(),
            "updated_at": order.updated_at.isoformat(),
            "raw_response": order.raw_response
        }

        return jsonify(order_data), 200

    except Exception as e:
        logger.error(f"Error fetching order {order_id}: {e}")
        return jsonify({"error": str(e)}), 500


# ═══════════════════════════════════════════════════════════
# 3️⃣ BROKER STATUS ENDPOINTS
# ═══════════════════════════════════════════════════════════

@crypto_bp.route("/broker/balance", methods=["GET"])
def get_broker_balance():
    """Get wallet balance from CoinSwitch."""
    try:
        broker = CryptoBroker()
        balance = broker.get_account_balance()
        return jsonify(balance), 200
    except Exception as e:
        logger.error(f"Error fetching balance: {e}")
        return jsonify({"error": str(e)}), 500


@crypto_bp.route("/broker/positions", methods=["GET"])
def get_broker_positions():
    """Get open positions from CoinSwitch."""
    try:
        symbol = request.args.get('symbol')
        broker = CryptoBroker()
        positions = broker.get_open_positions(symbol)
        return jsonify(positions), 200
    except Exception as e:
        logger.error(f"Error fetching positions: {e}")
        return jsonify({"error": str(e)}), 500


@crypto_bp.route("/broker/health", methods=["GET"])
def broker_health():
    """Check broker API health."""
    try:
        broker = CryptoBroker()
        health = broker.health_check()
        return jsonify(health), 200
    except Exception as e:
        logger.error(f"Error checking broker health: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


# ═══════════════════════════════════════════════════════════
# 4️⃣ BACKTEST ENDPOINTS
# ═══════════════════════════════════════════════════════════

@crypto_bp.route("/backtest/ichimoku/<symbol>", methods=["GET"])
def backtest_ichimoku(symbol):
    """Run Ichimoku backtest for symbol."""
    try:
        from app.crypto.services.data_provider import get_ohlcv_data
        from app.crypto.strategies.ichimoku_backtest import IchimokuBacktest
        
        data = get_ohlcv_data(symbol, interval='60m', period='90d')
        if data is None:
            return jsonify({'error': 'Could not fetch data'}), 400
        
        backtest = IchimokuBacktest(symbol)
        results = backtest.run(data)
        
        if not results:
            return jsonify({'error': 'Backtest failed'}), 500
        
        return jsonify({
            'symbol': symbol,
            'total_return_pct': results['total_return_pct'],
            'win_rate_pct': results['win_rate_pct'],
            'sharpe_ratio': results['sharpe_ratio'],
            'total_pnl': results['total_pnl'],
            'total_trades': results['total_trades'],
            'profit_factor': results['profit_factor']
        }), 200
    
    except Exception as e:
        logger.error(f"Error running backtest: {e}")
        return jsonify({'error': str(e)}), 500


@crypto_bp.route("/backtest/optimize/<symbol>", methods=["POST"])
def optimize_ichimoku(symbol):
    """Run Ichimoku optimization for symbol."""
    try:
        from app.crypto.services.data_provider import get_ohlcv_data
        from app.crypto.strategies.ichimoku_backtest import IchimokuBacktest
        
        data = get_ohlcv_data(symbol, interval='60m', period='90d')
        if data is None:
            return jsonify({'error': 'Could not fetch data'}), 400
        
        params = request.get_json() or {}
        
        backtest = IchimokuBacktest(symbol)
        optimization_df = backtest.optimize(
            data,
            tenkan_periods=params.get('tenkan_periods', [5, 9, 12, 15]),
            kijun_periods=params.get('kijun_periods', [20, 26, 30]),
            senkou_periods=params.get('senkou_periods', [44, 52, 60]),
            capital_pcts=params.get('capital_pcts', [0.15, 0.20, 0.25]),
            risk_reward_ratios=params.get('risk_reward_ratios', [5, 10, 15]),
            optimize_metric=params.get('optimize_metric', 'sharpe_ratio')
        )
        
        if optimization_df is None:
            return jsonify({'error': 'Optimization failed'}), 500
        
        best = optimization_df.iloc[0]
        
        return jsonify({
            'symbol': symbol,
            'total_combinations_tested': len(optimization_df),
            'best_parameters': {
                'tenkan_period': int(best['tenkan_period']),
                'kijun_period': int(best['kijun_period']),
                'senkou_period': int(best['senkou_period']),
                'capital_pct': float(best['capital_pct']),
                'risk_reward_ratio': int(best['risk_reward_ratio'])
            },
            'best_performance': {
                'total_return_pct': float(best['total_return_pct']),
                'win_rate_pct': float(best['win_rate_pct']),
                'sharpe_ratio': float(best['sharpe_ratio']),
                'profit_factor': float(best['profit_factor']),
                'total_trades': int(best['total_trades'])
            }
        }), 200
    
    except Exception as e:
        logger.error(f"Error running optimization: {e}")
        return jsonify({'error': str(e)}), 500


# ═══════════════════════════════════════════════════════════
# 5️⃣ STATUS & HEALTH ENDPOINTS
# ═══════════════════════════════════════════════════════════

@crypto_bp.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    try:
        broker = CryptoBroker()
        health = broker.health_check()
        return jsonify({
            "status": "ok",
            "service": "crypto_trading",
            "broker_status": health
        }), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@crypto_bp.route("/status", methods=["GET"])
def status():
    """Service status endpoint."""
    return jsonify({
        "status": "running",
        "service": "crypto_trading",
        "version": "1.0.0",
        "endpoints": {
            "webhook": "/crypto/webhook",
            "orders": "/crypto/orders/[latest|all|<order_id>]",
            "broker": "/crypto/broker/[balance|positions|health]",
            "backtest": "/crypto/backtest/[ichimoku/<symbol>|optimize/<symbol>]",
            "health": "/crypto/health"
        }
    }), 200
