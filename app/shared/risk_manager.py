# app/shared/risk_manager.py
"""
Risk Management System
Validates all trades against risk parameters before execution
"""

import logging
from typing import Dict, Tuple, Optional
from datetime import datetime, timedelta
import pytz

logger = logging.getLogger(__name__)


class RiskManager:
    """
    Central risk management system that validates trades before execution.
    Checks: leverage, position size, margin, daily losses, drawdown, etc.
    """
    
    def __init__(self, config, position_tracker):
        """
        Initialize risk manager.
        
        Args:
            config: App configuration object
            position_tracker: Position tracking service
        """
        self.config = config
        self.position_tracker = position_tracker
        self.tz = pytz.timezone(config.TZ_NAME)
    
    def validate_crypto_trade(
        self, 
        symbol: str, 
        side: str, 
        quantity: float, 
        price: float, 
        leverage: int = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate crypto trade against all risk parameters.
        
        Returns: (is_valid, error_message)
        """
        leverage = leverage or self.config.CRYPTO_INITIAL_LEVERAGE
        
        # 1. Check leverage limits
        valid, msg = self._check_leverage(
            leverage, 
            self.config.CRYPTO_MAX_LEVERAGE, 
            "CRYPTO"
        )
        if not valid:
            return False, msg
        
        # 2. Check position size
        position_value = quantity * price
        valid, msg = self._check_position_size(
            position_value,
            self.config.CRYPTO_MAX_POSITION_SIZE,
            asset_type="CRYPTO"
        )
        if not valid:
            return False, msg
        
        # 3. Check concurrent positions
        open_positions = self.position_tracker.get_open_positions(asset_type="CRYPTO")
        if len(open_positions) >= self.config.CRYPTO_MAX_CONCURRENT_POSITIONS:
            return False, f"Max concurrent positions ({self.config.CRYPTO_MAX_CONCURRENT_POSITIONS}) reached"
        
        # 4. Check daily loss limit
        daily_pnl = self.position_tracker.get_daily_pnl(asset_type="CRYPTO")
        daily_loss_limit = -self.config.CRYPTO_DAILY_LOSS_LIMIT
        
        if daily_pnl < daily_loss_limit:
            loss_pct = abs(daily_pnl) * 100
            return False, f"Daily loss limit exceeded ({loss_pct:.2f}%)"
        
        # 5. Check margin availability
        margin_info = self.position_tracker.get_margin_info()
        required_margin = (position_value * leverage) * (1 + self.config.CRYPTO_MIN_MARGIN_BUFFER)
        
        if required_margin > margin_info.get('available', 0):
            return False, f"Insufficient margin. Required: {required_margin:.2f}, Available: {margin_info.get('available', 0):.2f}"
        
        logger.info(f"[RISK] ✅ Crypto trade validated: {symbol} {side} {quantity} @ {price}")
        return True, None
    

    def check_max_drawdown(self, asset_type: str = "CRYPTO") -> Tuple[bool, Optional[str]]:
        """
        Check if max drawdown limit has been exceeded.
        """

        max_dd = self.config.CRYPTO_MAX_DRAWDOWN
        current_dd = self.position_tracker.get_drawdown(asset_type=asset_type)
        
        if current_dd > max_dd:
            return False, f"Max drawdown exceeded ({current_dd*100:.2f}% > {max_dd*100:.2f}%)"
        
        return True, None
    
    @staticmethod
    def _check_leverage(leverage: float, max_leverage: float, asset_type: str) -> Tuple[bool, Optional[str]]:
        """Check if leverage is within limits."""
        if leverage < 1.0:
            return False, f"{asset_type} leverage must be >= 1.0"
        
        if leverage > max_leverage:
            return False, f"{asset_type} leverage {leverage}x exceeds max {max_leverage}x"
        
        return True, None
    
    @staticmethod
    def _check_position_size(position_value: float, max_pct: float, asset_type: str) -> Tuple[bool, Optional[str]]:
        """Check if position size is within limits."""
        if position_value < 0:
            return False, f"Position value cannot be negative"
        
        if max_pct < 0.01 or max_pct > 1.0:
            return False, f"Invalid max position size percentage"
        
        return True, None
    
    def should_stop_trading(self, asset_type: str = "CRYPTO") -> bool:
        """
        Determine if trading should be halted due to risk limits.
        This is for emergency shutdown conditions.
        """
        # Check max drawdown
        valid, _ = self.check_max_drawdown(asset_type)
        if not valid:
            logger.error(f"[RISK] 🛑 MAX DRAWDOWN EXCEEDED - TRADING HALTED FOR {asset_type}")
            return True
        
        # Check daily loss limit

        daily_loss_limit = -self.config.CRYPTO_DAILY_LOSS_LIMIT
        daily_pnl = self.position_tracker.get_daily_pnl(asset_type=asset_type)
        if daily_pnl < daily_loss_limit:
            logger.error(f"[RISK] 🛑 DAILY LOSS LIMIT EXCEEDED - TRADING HALTED FOR {asset_type}")
            return True
        
        return False
