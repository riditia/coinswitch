# app/services/coinswitch_order.py
import logging
import json
import os
import time
import requests
import urllib
from urllib.parse import urlparse, urlencode
from cryptography.hazmat.primitives.asymmetric import ed25519
from app.shared.logger_service import log_broker_response

logger = logging.getLogger(__name__)

# === Environment Variables ===
COINSWITCH_API_KEY = os.getenv('COINSWITCH_API_KEY')
COINSWITCH_SECRET_KEY = os.getenv('COINSWITCH_SECRET_KEY')
COINSWITCH_BASE_URL = os.getenv('COINSWITCH_BASE_URL')

# === Utility Endpoints ===
TIME_ENDPOINT = "/trade/api/v2/time"
VALIDATE_KEYS_ENDPOINT = "/trade/api/v2/validate/keys"
PING_ENDPOINT = "/trade/api/v2/ping"

# === Wallet/Account Endpoints ===
WALLET_BALANCE_ENDPOINT = "/trade/api/v2/futures/wallet_balance"
PORTFOLIO_ENDPOINT = "/trade/api/v2/user/portfolio"
TRADING_FEE_ENDPOINT = "/trade/api/v2/tradingFee"
TRADE_INFO_ENDPOINT = "/trade/api/v2/tradeInfo"
TDS_ENDPOINT = "/trade/api/v2/tds"

# === Futures Order Endpoints ===
FUTURES_ORDER_ENDPOINT = "/trade/api/v2/futures/order"
FUTURES_OPEN_ORDERS_ENDPOINT = "/trade/api/v2/futures/orders/open"
FUTURES_CLOSED_ORDERS_ENDPOINT = "/trade/api/v2/futures/orders/closed"
FUTURES_CANCEL_ALL_ENDPOINT = "/trade/api/v2/futures/cancel_all"

# === Futures Position & Leverage Endpoints ===
FUTURES_POSITIONS_ENDPOINT = "/trade/api/v2/futures/positions"
FUTURES_LEVERAGE_ENDPOINT = "/trade/api/v2/futures/leverage"
FUTURES_ADD_MARGIN_ENDPOINT = "/trade/api/v2/futures/add_margin"
FUTURES_TRANSACTIONS_ENDPOINT = "/trade/api/v2/futures/transactions"

# === Futures Market Data Endpoints ===
FUTURES_TICKER_ENDPOINT = "/trade/api/v2/futures/ticker"
FUTURES_KLINES_ENDPOINT = "/trade/api/v2/futures/klines"
FUTURES_TRADES_ENDPOINT = "/trade/api/v2/futures/trades"
FUTURES_ORDER_BOOK_ENDPOINT = "/trade/api/v2/futures/order_book"
FUTURES_INSTRUMENT_INFO_ENDPOINT = "/trade/api/v2/futures/instrument_info"

module = "crypto"

class CryptoBroker:
    """CoinSwitch Futures API Broker with comprehensive endpoint support."""

    def __init__(self):
        """Initialize broker with API credentials."""
        self.api_key = COINSWITCH_API_KEY
        self.secret_key = COINSWITCH_SECRET_KEY
        self.api_url = COINSWITCH_BASE_URL

        if not self.api_key or not self.secret_key:
            logger.error("[ERROR] Credentials not found in environment")
            raise ValueError("CoinSwitch API credentials not configured")

        if not self.api_url:
            logger.error("[ERROR] API URL not configured")
            raise ValueError("CoinSwitch API URL not configured")

        logger.info("[OK] CryptoBroker initialized successfully")

    # ===== SIGNATURE GENERATION =====

    def _endpoint_from_full_url(self, full_url: str) -> str:
        """Extract path + ?query from a full URL for signature creation."""
        parsed = urlparse(full_url)
        path = parsed.path or ""
        query = ("?" + parsed.query) if parsed.query else ""
        return path + query


    def _get_signature(
        self, method: str, endpoint: str, params: dict, epoch_time: str, secret_hex: str
    ) -> str:
        """
        Create Ed25519 signature: METHOD + ENDPOINT + EPOCH_TIME
        
        For GET with params: append params to endpoint
        For POST/PUT/DELETE: endpoint stays the same, params go in body
        """
        unquote_endpoint = endpoint
        
        # For GET requests with params, append them to endpoint for signature
        if method.upper() == "GET" and params and len(params) != 0:
            endpoint += ('&', '?')[urlparse(endpoint).query == ''] + urlencode(params)
            unquote_endpoint = urllib.parse.unquote_plus(endpoint)
        
        # ✅ ALWAYS include epoch_time in signature message
        signature_msg = method.upper() + unquote_endpoint + epoch_time
        
        request_bytes = signature_msg.encode("utf-8")
        secret_key_bytes = bytes.fromhex(secret_hex)
        sk = ed25519.Ed25519PrivateKey.from_private_bytes(secret_key_bytes)
        signature_bytes = sk.sign(request_bytes)
        
        logger.debug(f"[SIGNATURE] Message: {signature_msg}")
        return signature_bytes.hex()

#     def _get_signature(
#     self, method: str, endpoint: str, params: dict, epoch_time: str, secret_hex: str
# ) -> str:
#         """
#         Create Ed25519 signature for: METHOD + ENDPOINT + EPOCH_TIME (for GET with params)
#         or METHOD + ENDPOINT + JSON_PAYLOAD + EPOCH_TIME (for POST/PUT/DELETE)
#         """
#         # ✅ For GET requests with params, create the full URL path for signature
#         if method.upper() == "GET" and params and len(params) != 0:
#             query_string = urlencode(params)
#             endpoint_with_params = endpoint + '?' + query_string
#             unquote_endpoint = urllib.parse.unquote_plus(endpoint_with_params)
#         else:
#             unquote_endpoint = urllib.parse.unquote_plus(endpoint)

#         # ✅ Signature: METHOD + ENDPOINT (with params if GET) + EPOCH_TIME
#         signature_msg = method.upper() + unquote_endpoint + epoch_time
        
#         logger.debug(f"[SIGNATURE] Method: {method}, Endpoint: {unquote_endpoint}, Epoch: {epoch_time}")
        
#         request_bytes = signature_msg.encode("utf-8")
#         secret_key_bytes = bytes.fromhex(secret_hex)
#         sk = ed25519.Ed25519PrivateKey.from_private_bytes(secret_key_bytes)
#         signature_bytes = sk.sign(request_bytes)
        
#         return signature_bytes.hex()

    def _make_request(self, method: str, endpoint: str, params: dict = None, payload: dict = None) -> dict:
        """Generic request handler with signature generation."""
        
        if params is None:
            params = {}
        if payload is None:
            payload = {}
        
        epochtime = str(int(time.time() * 1000))
        
        try:
            # ✅ Generate signature with epoch_time
            signature = self._get_signature(method, endpoint, params, epochtime, self.secret_key)
            
            headers = {
                'Content-Type': 'application/json',
                'X-AUTH-SIGNATURE': signature,
                'X-AUTH-APIKEY': self.api_key,
                'X-AUTH-EPOCH': epochtime,  # ✅ ALWAYS include epoch header
            }
            
            url = self.api_url.rstrip('/') + endpoint
            
            if method.upper() == "GET":
                if params and len(params) > 0:
                    url += ('&' if urlparse(url).query else '?') + urlencode(params)
                response = requests.get(url, headers=headers, timeout=15)
            elif method.upper() == "POST":
                response = requests.post(url, json=payload, headers=headers, timeout=15)
            elif method.upper() == "PUT":
                response = requests.put(url, json=payload, headers=headers, timeout=15)
            elif method.upper() == "DELETE":
                response = requests.delete(url, json=payload, headers=headers, timeout=15)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            # Parse response
            try:
                parsed = response.json()
            except ValueError:
                parsed = {"raw_text": response.text}

            broker_result = {
                "status_code": response.status_code,
                "ok": response.ok,
                "response": parsed,
            }
            print(broker_result)
            if not response.ok:
                logger.warning(
                    f"[WARN] make_request Warning {response.status_code}: {parsed}"
                )

            log_broker_response(module, {"broker_result": broker_result})
            return broker_result

        except Exception as e:
            logger.error(f"[ERROR] Request failed: {e}")
            err_result = {
                "statusCode": None,
                "ok": False,
                "response": {"error": str(e)}
            }
            log_broker_response(module, {"broker_result": err_result})
            return err_result

    # ===== UTILITY ENDPOINTS =====

    def ping(self) -> dict:
        """Ping the CoinSwitch API to verify connection."""
        return self._make_request("GET", PING_ENDPOINT, {}, {})

    def get_server_time(self) -> dict:
        """Get server time for epoch synchronization."""
        return self._make_request("GET", TIME_ENDPOINT, {}, {})

    def validate_keys(self) -> dict:
        """Validate API keys are correctly configured."""
        return self._make_request("GET", VALIDATE_KEYS_ENDPOINT, {}, {})

    # ===== WALLET & ACCOUNT ENDPOINTS =====

    def get_wallet_balance(self) -> dict:
        """Fetch futures wallet balance."""
        return self._make_request("GET", WALLET_BALANCE_ENDPOINT, {}, {})

    def get_portfolio(self) -> dict:
        """Fetch user portfolio for spot trading."""
        return self._make_request("GET", PORTFOLIO_ENDPOINT, {}, {})

    def get_trading_fee(self, exchange: str) -> dict:
        """
        Fetch trading fees for specific exchange.
        
        Args:
            exchange: Exchange name (e.g., 'coinswitchx', 'wazirx')
        """
        params = {"exchange": exchange}
        return self._make_request("GET", TRADING_FEE_ENDPOINT, params, {})

    def get_trade_info(self) -> dict:
        """Get basic trading information including min/max for active coins."""
        return self._make_request("GET", TRADE_INFO_ENDPOINT, {}, {})

    def get_tds(self) -> dict:
        """Get Tax Deducted at Source (TDS) accumulated on orders."""
        return self._make_request("GET", TDS_ENDPOINT, {}, {})

    # ===== FUTURES ORDER MANAGEMENT =====

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float = None,
        trigger_price: float = None,
        exchange: str = "EXCHANGE_2",
        position_side: str = "LONG",
        reduce_only: bool = False,
    ) -> dict:
        """
        Place a futures order.
        
        Args:
            symbol: Trading pair (e.g., 'BTC/USDT')
            side: 'BUY' or 'SELL'
            order_type: 'LIMIT', 'MARKET', 'STOP_LOSS', etc.
            quantity: Order quantity
            price: Limit price (required for LIMIT orders)
            trigger_price: Trigger price for stop loss orders
            exchange: Exchange identifier
            position_side: 'LONG' or 'SHORT'
            reduce_only: True to reduce position only
        """
        payload = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
            "exchange": exchange,
            "position_side": position_side,
            "reduce_only": reduce_only,
        }
        
        if price is not None:
            payload["price"] = price
        if trigger_price is not None:
            payload["trigger_price"] = trigger_price

        logger.info(f"[ORDER] Placing {side} order for {symbol}: {quantity} @ {price}")
        return self._make_request("POST", FUTURES_ORDER_ENDPOINT, {}, payload)

    def get_open_orders(
        self, symbol: str = None, exchange: str = "EXCHANGE_2"
    ) -> dict:
        """
        Fetch open futures orders.
        
        Args:
            symbol: Optional filter by trading pair
            exchange: Exchange identifier
        """
        params = {"exchange": exchange}
        if symbol:
            params["symbol"] = symbol

        return self._make_request("GET", FUTURES_OPEN_ORDERS_ENDPOINT, params, {})

    def get_closed_orders(
        self,
        symbol: str = None,
        from_time: int = None,
        to_time: int = None,
        count: int = 50,
        exchange: str = "EXCHANGE_2",
    ) -> dict:
        """
        Fetch closed futures orders.
        
        Args:
            symbol: Optional filter by trading pair
            from_time: Start timestamp in milliseconds
            to_time: End timestamp in milliseconds
            count: Number of orders to return (max 500)
            exchange: Exchange identifier
        """
        params = {
            "exchange": exchange,
            "count": min(count, 500),  # Max 500 per API
        }
        
        if symbol:
            params["symbol"] = symbol
        if from_time is not None:
            params["from_time"] = from_time
        if to_time is not None:
            params["to_time"] = to_time

        return self._make_request("GET", FUTURES_CLOSED_ORDERS_ENDPOINT, params, {})

    def cancel_order(self, order_id: str, exchange: str = "EXCHANGE_2") -> dict:
        """
        Cancel a specific futures order.
        
        Args:
            order_id: Order ID to cancel
            exchange: Exchange identifier
        """
        payload = {"order_id": order_id, "exchange": exchange}
        logger.info(f"[CANCEL] Cancelling order: {order_id}")
        return self._make_request("DELETE", FUTURES_ORDER_ENDPOINT, {}, payload)

    def update_order(
        self,
        order_id: str,
        new_price: float = None,
        new_quantity: float = None,
        trigger_price: float = None,
        exchange: str = "EXCHANGE_2",
    ) -> dict:
        """
        Update an existing futures order.
        
        Args:
            order_id: Order ID to update
            new_price: New limit price
            new_quantity: New order quantity
            trigger_price: New trigger price for stop orders
            exchange: Exchange identifier
        """
        payload = {
            "order_id": order_id,
            "exchange": exchange,
        }
        
        if new_price is not None:
            payload["price"] = new_price
        if new_quantity is not None:
            payload["quantity"] = new_quantity
        if trigger_price is not None:
            payload["trigger_price"] = trigger_price

        logger.info(f"[UPDATE] Updating order {order_id}")
        return self._make_request("PUT", FUTURES_ORDER_ENDPOINT, {}, payload)

    def cancel_all_orders(self, symbol: str = None, exchange: str = "EXCHANGE_2") -> dict:
        """
        Cancel all open futures orders.
        
        Args:
            symbol: Optional filter by specific symbol
            exchange: Exchange identifier
        """
        payload = {"exchange": exchange}
        if symbol:
            payload["symbol"] = symbol

        logger.warning("[CANCEL] Cancelling ALL open orders")
        return self._make_request("POST", FUTURES_CANCEL_ALL_ENDPOINT, {}, payload)

    # ===== FUTURES POSITION MANAGEMENT =====

    def get_open_positions(self, symbol: str = None, exchange: str = "EXCHANGE_2") -> dict:
        """
        Fetch open futures positions.
        
        Args:
            symbol: Optional filter by trading pair
            exchange: Exchange identifier
        """
        params = {"exchange": exchange}
        if symbol:
            params["symbol"] = symbol

        return self._make_request("GET", FUTURES_POSITIONS_ENDPOINT, params, {})

    def update_leverage(
        self, symbol: str, leverage: int, exchange: str = "EXCHANGE_2"
    ) -> dict:
        """
        Update leverage for a futures position.
        
        Args:
            symbol: Trading pair (e.g., 'BTC/USDT')
            leverage: Leverage multiplier (e.g., 2, 5, 10)
            exchange: Exchange identifier
        """
        payload = {
            "symbol": symbol,
            "leverage": leverage,
            "exchange": exchange,
        }

        logger.info(f"[LEVERAGE] Setting {symbol} leverage to {leverage}x")
        return self._make_request("POST", FUTURES_LEVERAGE_ENDPOINT, {}, payload)

    def get_leverage(self, symbol: str, exchange: str = "EXCHANGE_2") -> dict:
        """
        Get current leverage for a symbol.
        
        Args:
            symbol: Trading pair
            exchange: Exchange identifier
        """
        params = {"symbol": symbol, "exchange": exchange}
        return self._make_request("GET", FUTURES_LEVERAGE_ENDPOINT, params, {})

    def add_margin(
        self, symbol: str, amount: float, exchange: str = "EXCHANGE_2"
    ) -> dict:
        """
        Add margin to a futures position.
        
        Args:
            symbol: Trading pair
            amount: Amount of margin to add
            exchange: Exchange identifier
        """
        payload = {
            "symbol": symbol,
            "amount": amount,
            "exchange": exchange,
        }

        logger.info(f"[MARGIN] Adding {amount} margin to {symbol}")
        return self._make_request("POST", FUTURES_ADD_MARGIN_ENDPOINT, {}, payload)

    def get_transactions(
        self,
        symbol: str = None,
        from_time: int = None,
        to_time: int = None,
        count: int = 50,
        exchange: str = "EXCHANGE_2",
    ) -> dict:
        """
        Fetch futures transaction history.
        
        Args:
            symbol: Optional filter by trading pair
            from_time: Start timestamp in milliseconds
            to_time: End timestamp in milliseconds
            count: Number of transactions to return
            exchange: Exchange identifier
        """
        params = {
            "exchange": exchange,
            "count": min(count, 500),
        }
        
        if symbol:
            params["symbol"] = symbol
        if from_time is not None:
            params["from_time"] = from_time
        if to_time is not None:
            params["to_time"] = to_time

        return self._make_request("GET", FUTURES_TRANSACTIONS_ENDPOINT, params, {})

    # ===== FUTURES MARKET DATA =====

    def get_ticker(self, symbol: str, exchange: str) -> dict:
        """
        Get current ticker data for a futures symbol.
        
        Args:
            symbol: Trading pair (e.g., 'BTC/USDT')
            exchange: Exchange identifier
        """
        params = {"symbol": symbol, "exchange": exchange}
        return self._make_request("GET", FUTURES_TICKER_ENDPOINT, params, {})

    def get_klines(self, symbol: str, interval: str, start_time: int = None,
               end_time: int = None, limit: int = 100, exchange: str = "EXCHANGE_2") -> dict:
        """Fetch candlestick data (klines) for a futures symbol."""
    
        # ✅ Build COMPLETE params dict FIRST
        params = {
            "symbol": symbol,
            "interval": interval,
            "exchange": exchange,
            "limit": min(limit, 1000),
        }
        
        # ✅ Add optional params BEFORE signature generation
        if start_time is not None:
            params['start_time'] = start_time
        if end_time is not None:
            params['end_time'] = end_time
        
        # ✅ CORRECT: Pass params as 3rd arg, empty dict as 4th
        return self._make_request("GET", FUTURES_KLINES_ENDPOINT, params, {})

    def get_trades(
        self,
        symbol: str,
        limit: int = 100,
        exchange: str = "EXCHANGE_2",
    ) -> dict:
        """
        Fetch recent trades for a futures symbol.
        
        Args:
            symbol: Trading pair
            limit: Number of trades to return
            exchange: Exchange identifier
        """
        params = {
            "symbol": symbol,
            "exchange": exchange,
            "limit": min(limit, 1000),
        }

        return self._make_request("GET", FUTURES_TRADES_ENDPOINT, params, {})

    def get_order_book(
        self,
        symbol: str,
        limit: int = 20,
        exchange: str = "EXCHANGE_2",
    ) -> dict:
        """
        Fetch order book (L1 depth) for a futures symbol.
        
        Args:
            symbol: Trading pair
            limit: Number of levels (20, 50, 100, etc.)
            exchange: Exchange identifier
        """
        params = {
            "symbol": symbol,
            "exchange": exchange,
            "limit": limit,
        }

        return self._make_request("GET", FUTURES_ORDER_BOOK_ENDPOINT, params, {})

    def get_l2_order_book(
        self,
        symbol: str,
        limit: int = 20,
        exchange: str = "EXCHANGE_2",
    ) -> dict:
        """
        Fetch L2 order book for a futures symbol.
        
        Args:
            symbol: Trading pair
            limit: Number of levels (20, 50, 100, etc.)
            exchange: Exchange identifier
        """
        params = {
            "symbol": symbol,
            "exchange": exchange,
            "limit": limit,
            "level": 2,
        }

        return self._make_request("GET", FUTURES_ORDER_BOOK_ENDPOINT, params, {})

    def get_instrument_info(
        self, symbol: str = None, exchange: str = "EXCHANGE_2"
    ) -> dict:
        """
        Fetch instrument information (contract specs, limits, etc.).
        
        Args:
            symbol: Optional filter by trading pair
            exchange: Exchange identifier
        """
        params = {"exchange": exchange}
        if symbol:
            params["symbol"] = symbol

        return self._make_request("GET", FUTURES_INSTRUMENT_INFO_ENDPOINT, params, {})
