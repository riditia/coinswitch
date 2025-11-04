# app/shared/position_tracker.py
"""
Position Tracking System
Tracks open positions, calculates P&L, monitors margin, etc.
"""

import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import pytz

logger = logging.getLogger(__name__)


class PositionTracker:
    """
    Tracks all open positions in real-time.
    Calculates P&L, margin usage, drawdown, etc.
    """
    
    def __init__(self, config, broker):
        """
        Initialize position tracker.
        
        Args:
            config: App configuration
            broker: Broker service (CryptoBroker or EquityBroker)
        """
        self.config = config
        self.broker = broker
        self.tz = pytz.timezone(config.TZ_NAME)
        self._cache_positions = {}
        self._cache_timestamp = None
        self._cache_duration = 10  # seconds
    
    def get_open_positions(self, asset_type: str = "CRYPTO", symbol: str = None) -> List[Dict]:
        """
        Get all open positions for given asset type.
        Uses caching to avoid excessive API calls.
        
        Args:
            asset_type: "CRYPTO" or "EQUITY"
            symbol: Optional filter by symbol
        
        Returns: List of position dicts
        """
        # Check cache
        cache_key = f"{asset_type}:{symbol or 'all'}"
        now = datetime.now()
        
        if (self._cache_positions.get(cache_key) is not None and 
            self._cache_timestamp and 
            (now - self._cache_timestamp).total_seconds() < self._cache_duration):
            return self._cache_positions[cache_key]
        
        # Fetch from broker
        try:
            if asset_type == "CRYPTO":
                result = self.broker.get_open_positions(symbol=symbol)
                positions = result.get('response', {}).get('data', [])
            else:
                # For equity, you'd call your equity broker
                positions = []
            
            self._cache_positions[cache_key] = positions
            self._cache_timestamp = now
            
            return positions
        
        except Exception as e:
            logger.error(f"Error fetching positions: {e}")
            return []
    
    def get_daily_pnl(self, asset_type: str = "CRYPTO") -> float:
        """
        Calculate daily P&L percentage.
        
        Returns: P&L as percentage (0.05 = 5%)
        """
        try:
            if asset_type == "CRYPTO":
                # Fetch wallet balance
                balance = self.broker.get_wallet_balance()
                balance_data = balance.get('response', {}).get('data', {})
                
                current_balance = float(balance_data.get('balance', 0))
                starting_balance = float(balance_data.get('initial_balance', current_balance))
                
                if starting_balance == 0:
                    return 0.0
                
                pnl_pct = (current_balance - starting_balance) / starting_balance
                return pnl_pct
            else:
                # For equity, implement similar logic
                return 0.0
        
        except Exception as e:
            logger.error(f"Error calculating daily P&L: {e}")
            return 0.0
    
    def get_margin_info(self) -> Dict:
        """
        Get current margin information.
        
        Returns: {
            'total_margin': float,
            'available': float,
            'used': float,
            'margin_level': float
        }
        """
        try:
            balance = self.broker.get_wallet_balance()
            balance_data = balance.get('response', {}).get('data', {})
            
            return {
                'total_margin': float(balance_data.get('balance', 0)),
                'available': float(balance_data.get('available', 0)),
                'used': float(balance_data.get('used', 0)),
                'margin_level': float(balance_data.get('margin_level', 0))
            }
        
        except Exception as e:
            logger.error(f"Error fetching margin info: {e}")
            return {'total_margin': 0, 'available': 0, 'used': 0, 'margin_level': 0}
    
    def get_drawdown(self, asset_type: str = "CRYPTO") -> float:
        """
        Calculate current drawdown from peak equity.
        
        Returns: Drawdown as percentage (0.10 = 10%)
        """
        # This requires tracking peak equity - simplified for now
        # In production, store peak daily equity in database
        try:
            margin_info = self.get_margin_info()
            current = margin_info['total_margin']
            
            # Get peak from database (TODO: implement)
            peak = current  # Placeholder
            
            if peak == 0:
                return 0.0
            
            drawdown = (peak - current) / peak
            return max(0, drawdown)
        
        except Exception as e:
            logger.error(f"Error calculating drawdown: {e}")
            return 0.0
    
    def clear_cache(self):
        """Clear position cache."""
        self._cache_positions = {}
        self._cache_timestamp = None
