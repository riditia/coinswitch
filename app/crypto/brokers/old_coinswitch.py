# app/crypto/brokers/coinswitch.py

import logging
import requests
import json
import time
from cryptography.hazmat.primitives.asymmetric import ed25519
from urllib.parse import urlparse, urlencode
import urllib.parse
import os

logger = logging.getLogger(__name__)


class CryptoBroker1:
    """CoinSwitch API Broker"""
    
    def __init__(self):
        """Initialize broker with API credentials."""
        self.api_key = os.getenv('COINSWITCH_API_KEY')
        self.secret_key = os.getenv('COINSWITCH_SECRET_KEY')
        
        if not self.api_key or not self.secret_key:
            logger.error("[ERROR] API keys not found in environment")
            raise ValueError("CoinSwitch API keys not configured")
        
        logger.info("[OK] CryptoBroker initialized")

    
    def health_check(self):
        """Check broker connection."""
        try:
            response = self._make_request('GET', '/trade/api/v2/ping', {})
            return {'status': 'ok'} if 'message' in response else {'status': 'error'}
        except:
            return {'status': 'error'}


    def get_account_balance(self):
        """Get wallet balance."""
        try:
            response = self._make_request('GET', '/wallet_balance', {})
            return response
        except Exception as e:
            logger.error(f"Error fetching balance: {e}")
            return {'error': str(e)}


    def get_candles(self, symbol, interval, start_time, end_time, exchange='coinswitchx'):
        """Get candlestick data from CoinSwitch API."""
        try:
            params = {
                'exchange': exchange,
                'symbol': symbol,
                'interval': interval,
                'start_time': start_time,
                'end_time': end_time
            }
            
            response = self._make_request('GET', '/trade/api/v2/candles', params)
            
            if response and 'data' in response:
                candles = response['data']
                logger.info(f"[OK] Fetched {len(candles)} candles")
                return candles
            
            logger.warning(f"[WARN] No candles in response: {response}")
            return []
        
        except Exception as e:
            logger.error(f"[ERROR] Error fetching candles: {e}")
            import traceback
            traceback.print_exc()
            return []


    def place_order(self, order_params):
        """Place a trade order."""
        try:
            response = self._make_request('POST', '/trade/api/v2/order', order_params)
            return response
        except Exception as e:
            logger.error(f"Error placing order: {e}")
            return {'error': str(e)}


    def _get_signature(self, method, endpoint, params, epoch_time):
        """
        Generate ED25519 signature using exact CoinSwitch algorithm.
        
        From CoinSwitch docs:
        - Append query params to endpoint for GET requests
        - Unquote the endpoint
        - signature_msg = method + unquote_endpoint + epoch_time
        """
        try:
            unquote_endpoint = endpoint
            
            # For GET with params, append to endpoint
            if method == "GET" and len(params) != 0:
                # Add ? or & based on existing query
                endpoint += ('&', '?')[urlparse(endpoint).query == ''] + urlencode(params)
                # Unquote for signature
                unquote_endpoint = urllib.parse.unquote_plus(endpoint)
            
            # Build signature message
            signature_msg = method + unquote_endpoint + epoch_time
            
            # Sign with ED25519
            request_string = bytes(signature_msg, 'utf-8')
            secret_key_bytes = bytes.fromhex(self.secret_key)
            secret_key_obj = ed25519.Ed25519PrivateKey.from_private_bytes(secret_key_bytes)
            signature_bytes = secret_key_obj.sign(request_string)
            signature = signature_bytes.hex()
            
            logger.debug(f"[SIGNATURE] Method: {method}")
            logger.debug(f"[SIGNATURE] Endpoint: {endpoint}")
            logger.debug(f"[SIGNATURE] Unquote: {unquote_endpoint}")
            logger.debug(f"[SIGNATURE] Epoch: {epoch_time}")
            
            return signature
        
        except Exception as e:
            logger.error(f"[ERROR] Signature generation failed: {e}")
            import traceback
            traceback.print_exc()
            return None


    def _make_request(self, method, endpoint, params=None, payload=None):
        """
        Make signed API request to CoinSwitch.
        
        Args:
            method: 'GET', 'POST', 'DELETE'
            endpoint: API endpoint (e.g., '/trade/api/v2/candles')
            params: Query parameters (dict)
            payload: Request body (dict) for POST/DELETE
        
        Returns:
            dict: API response
        """
        try:
            if params is None:
                params = {}
            if payload is None:
                payload = {}
            
            epoch_time = str(int(time.time() * 1000))
            
            # Generate signature
            signature = self._get_signature(method, endpoint, params, epoch_time)
            if not signature:
                return {'error': 'Signature generation failed'}
            
            # Build headers
            headers = {
                'Content-Type': 'application/json',
                'X-AUTH-SIGNATURE': signature,
                'X-AUTH-APIKEY': self.api_key,
                'X-AUTH-EPOCH': epoch_time
            }
            
            # Build URL
            url = f"https://coinswitch.co{endpoint}"
            
            # Make request
            if method == "GET":
                logger.debug(f"[GET] URL: {url}, Params: {params}")
                response = requests.get(url, params=params, headers=headers, timeout=10)
            
            elif method == "POST":
                logger.debug(f"[POST] URL: {url}")
                response = requests.post(url, headers=headers, json=payload, timeout=10)
            
            elif method == "DELETE":
                logger.debug(f"[DELETE] URL: {url}")
                response = requests.delete(url, headers=headers, json=payload, timeout=10)
            
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            # Parse response
            logger.debug(f"[RESPONSE] Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                logger.debug(f"[OK] Response: {result}")
                return result
            else:
                error_msg = f"HTTP {response.status_code}: {response.text}"
                logger.error(f"[ERROR] {error_msg}")
                return {'error': error_msg}
        
        except Exception as e:
            logger.error(f"[ERROR] Request failed: {e}")
            import traceback
            traceback.print_exc()
            return {'error': str(e)}


    def get_ticker(self, symbol, exchange='c2c2'):
        """
        Get current ticker data (live price).
        
        Args:
            symbol: Trading pair (e.g., 'ETH/USDT')
            exchange: 'coinswitchx', 'wazirx', 'c2c1', 'c2c2'
        
        Returns:
            dict: Ticker data with live price
        """
        try:
            params = {
                'exchange': exchange,
                'symbol': symbol
            }
            
            response = self._make_request('GET', '/trade/api/v2/24hr/ticker', params)
            
            if response and 'data' in response:
                # Data is nested under exchange name
                if exchange in response['data']:
                    ticker_data = response['data'][exchange]
                    logger.info(f"[OK] Got live price: ${ticker_data.get('lastPrice')}")
                    return ticker_data
            
            logger.warning(f"[WARN] No ticker data for {exchange}")
            return None
        
        except Exception as e:
            logger.error(f"[ERROR] Error fetching ticker: {e}")
            return None
