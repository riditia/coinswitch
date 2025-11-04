# app/crypto/services/coinswitch_websocket.py

import socketio
import logging
import threading
import time
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

BASE_URL = "https://ws.coinswitch.co"
HANDSHAKE_PATH = "/pro/realtime-rates-socket/spot/balance-updates"
NAMESPACE = "/balanceupdates"


class CoinSwitchWebSocket:
    """Real-time balance updates from CoinSwitch WebSocket API."""
    
    def __init__(self, api_key: str):
        """Initialize WebSocket connection."""
        self.api_key = api_key
        self.sio = socketio.Client(
            reconnection=True,
            reconnection_attempts=5,
            reconnection_delay=1,
            reconnection_delay_max=5
        )
        self.balance_data = {}
        self.is_connected = False
        self.is_subscribed = False
        self.lock = threading.Lock()
        
        self._register_handlers()
    
    def _register_handlers(self):
        """Register WebSocket event handlers."""
        
        @self.sio.event(namespace=NAMESPACE)
        def connect():
            logger.info("[OK] Connected to CoinSwitch WebSocket")
            self.is_connected = True
            time.sleep(0.5)
            self._subscribe()
        
        @self.sio.on("FETCH_BALANCE_UPDATES", namespace=NAMESPACE)
        def on_balance_update(data):
            """Handle both subscription confirmation and actual balance data."""
            logger.debug(f"[EVENT] FETCH_BALANCE_UPDATES: {data}")
            
            with self.lock:
                # Check if this is subscription confirmation
                if isinstance(data, dict):
                    if data.get('success') == 'true' or data.get('message'):
                        logger.info(f"[OK] Subscription confirmed: {data.get('message', data)}")
                        self.is_subscribed = True
                    else:
                        # This is actual balance data
                        self.balance_data = data
                        logger.info(f"[BALANCE] Updated: {data}")
                else:
                    self.balance_data = data
                    logger.info(f"[BALANCE] Updated: {data}")
        
        @self.sio.on("*", namespace=NAMESPACE)
        def catch_all(event, data):
            """Catch all events for debugging."""
            logger.debug(f"[ALL EVENTS] {event}: {data}")
            
            # Check if this might be balance data
            if isinstance(data, dict):
                # Look for balance-like data (has asset keys like 'inr', 'btc', etc.)
                if not data.get('success') and not data.get('message'):
                    if any(key.lower() in ['inr', 'btc', 'eth', 'usdt'] for key in data.keys()):
                        logger.info(f"[BALANCE DETECTED] {data}")
                        with self.lock:
                            self.balance_data = data
        
        @self.sio.event(namespace=NAMESPACE)
        def disconnect():
            logger.warning("[WARN] Disconnected from CoinSwitch WebSocket")
            self.is_connected = False
    
    def _subscribe(self):
        """Subscribe to balance updates."""
        try:
            logger.info("[SUBSCRIBE] Sending subscription request...")
            self.sio.emit(
                "FETCH_BALANCE_UPDATES",
                {
                    "apikey": self.api_key,
                    "event": "subscribe"
                },
                namespace=NAMESPACE
            )
            logger.info("[OK] Subscription request sent")
            
            # Wait for subscription confirmation
            max_wait = 5
            waited = 0
            while waited < max_wait and not self.is_subscribed:
                time.sleep(0.5)
                waited += 0.5
            
            if self.is_subscribed:
                logger.info("[OK] Subscription confirmed")
            else:
                logger.warning("[WARN] Subscription confirmation timeout")
        
        except Exception as e:
            logger.error(f"[ERROR] Failed to subscribe: {e}")
    
    def connect(self, timeout=15):
        """Connect to WebSocket with timeout."""
        try:
            logger.info("[CONNECT] Connecting to CoinSwitch WebSocket...")
            self.sio.connect(
                BASE_URL,
                namespaces=[NAMESPACE],
                socketio_path=HANDSHAKE_PATH.lstrip("/"),
                wait_timeout=timeout,
                headers={'User-Agent': 'CoinSwitch-Trading-Bot/1.0'}
            )
            
            # Give it time to receive balance data
            logger.info("[WAIT] Waiting for balance data...")
            time.sleep(3)
            
            logger.info("[OK] WebSocket connected")
            return True
        
        except Exception as e:
            logger.error(f"[ERROR] WebSocket connection failed: {e}")
            self.is_connected = False
            return False
    
    def disconnect(self):
        """Disconnect from WebSocket."""
        try:
            if self.is_connected:
                self.sio.disconnect(namespace=NAMESPACE)
                logger.info("[OK] WebSocket disconnected")
        except Exception as e:
            logger.error(f"[ERROR] Disconnect failed: {e}")
    
    def get_balance(self, asset: str = "inr") -> Optional[float]:
        """
        Get balance for specific asset.
        
        Args:
            asset: Asset name (e.g., 'inr', 'btc', 'eth')
        
        Returns:
            Available balance or None
        """
        with self.lock:
            asset_lower = asset.lower()
            
            if asset_lower in self.balance_data:
                balance_obj = self.balance_data[asset_lower]
                
                # Handle different balance object formats
                if isinstance(balance_obj, dict):
                    return float(balance_obj.get('free_balance', 0))
                else:
                    return float(balance_obj)
        
        return None
    
    def get_all_balances(self) -> Dict[str, Dict[str, float]]:
        """Get all balances."""
        with self.lock:
            return self.balance_data.copy()


# Global instance
_websocket_instance = None


def initialize_websocket(api_key: str, timeout: int = 15) -> Optional[CoinSwitchWebSocket]:
    """Initialize WebSocket connection."""
    global _websocket_instance
    
    try:
        _websocket_instance = CoinSwitchWebSocket(api_key)
        if _websocket_instance.connect(timeout=timeout):
            return _websocket_instance
        else:
            return None
    except Exception as e:
        logger.error(f"[ERROR] Failed to initialize WebSocket: {e}")
        return None


def get_websocket_instance() -> Optional[CoinSwitchWebSocket]:
    """Get global WebSocket instance."""
    global _websocket_instance
    return _websocket_instance
