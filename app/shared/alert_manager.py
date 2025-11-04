# app/shared/alert_manager.py
"""
Centralized Alert/Notification System
Integrates with existing telegram_service for notifications
Handles rate limiting and alert history logging
"""

import logging
from typing import Optional, Dict
from datetime import datetime, timedelta
from collections import defaultdict
from app.shared import telegram_service

logger = logging.getLogger(__name__)


class AlertManager:
    """
    Centralized alert management with rate limiting and multiple channels.
    Integrates with existing telegram_service for Telegram notifications.
    """
    
    def __init__(self, config):
        """
        Initialize alert manager.
        
        Args:
            config: App configuration object
        """
        self.config = config
        self._alert_cooldowns = defaultdict(lambda: None)  # Track last alert times per alert_id
        self._alert_counter = defaultdict(int)  # Track alert counts
    
    def send_trade_alert(
        self, 
        trade_type: str,  # 'BUY' or 'SELL'
        symbol: str, 
        quantity: float, 
        price: float,
        leverage: int = 1,
        asset_type: str = "CRYPTO",
        order_id: str = None
    ) -> bool:
        """
        Send alert for trade execution.
        
        Args:
            trade_type: BUY or SELL
            symbol: Trading symbol
            quantity: Order quantity
            price: Execution price
            leverage: Leverage used
            asset_type: CRYPTO or EQUITY
            order_id: Optional order ID from broker
        
        Returns: True if alert sent
        """
        emoji = "🟢" if trade_type == "BUY" else "🔴"
        
        message = f"""{emoji} <b>{trade_type} Order Executed</b>

<b>Asset Type</b>: {asset_type}
<b>Symbol</b>: {symbol}
<b>Action</b>: {trade_type}
<b>Quantity</b>: {quantity:.6f}
<b>Price</b>: ₹{price:.2f}
<b>Leverage</b>: {leverage}x
{f"<b>Order ID</b>: {order_id}" if order_id else ""}

⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
        
        alert_id = f"trade:{symbol}:{trade_type}"
        return self.send_alert(message, level="TRADE", alert_id=alert_id)
    
    def send_signal_alert(
        self, 
        symbol: str, 
        signal: str, 
        confidence: float = None,
        details: str = None
    ) -> bool:
        """
        Send alert for signal detection.
        
        Args:
            symbol: Trading symbol
            signal: Signal type (BUY, SELL, HOLD, etc.)
            confidence: Confidence level (0-1)
            details: Additional details
        
        Returns: True if alert sent
        """
        emoji = "📈" if signal == "BUY" else "📉" if signal == "SELL" else "⏸️"
        
        message = f"""{emoji} <b>{signal} Signal Detected</b>

<b>Symbol</b>: {symbol}
<b>Signal Type</b>: {signal}
{f"<b>Confidence</b>: {confidence*100:.1f}%" if confidence else ""}
{f"<b>Details</b>: {details}" if details else ""}

⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
        
        alert_id = f"signal:{symbol}:{signal}"
        return self.send_alert(message, level="INFO", alert_id=alert_id)
    
    def send_error_alert(
        self, 
        error_msg: str, 
        context: Dict = None,
        exception: Exception = None
    ) -> bool:
        """
        Send alert for errors.
        
        Args:
            error_msg: Error message
            context: Additional context dict
            exception: Exception object for traceback
        
        Returns: True if alert sent
        """
        context_str = ""
        if context:
            context_str = "\n".join([f"• {k}: {v}" for k, v in context.items()])
        
        message = f"""❌ <b>Error Occurred</b>

<b>Error</b>: {error_msg}
{f"<b>Context</b>:\n{context_str}" if context_str else ""}
{f"<b>Exception</b>: {str(exception)}" if exception else ""}

⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
        
        alert_id = f"error:{error_msg[:20]}"
        # Errors always sent, no rate limiting
        return self._send_alert_to_channels(message, level="ERROR")
    
    def send_risk_warning(
        self, 
        warning: str, 
        asset_type: str = "CRYPTO",
        value: float = None
    ) -> bool:
        """
        Send risk warning alert.
        
        Args:
            warning: Warning message
            asset_type: CRYPTO or EQUITY
            value: Optional numeric value (e.g., drawdown %)
        
        Returns: True if alert sent
        """
        message = f"""⚠️ <b>Risk Warning</b>

<b>Asset Type</b>: {asset_type}
<b>Warning</b>: {warning}
{f"<b>Value</b>: {value}" if value else ""}

⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
        
        alert_id = f"risk:{asset_type}:{warning[:20]}"
        # Warnings always sent, no rate limiting
        return self._send_alert_to_channels(message, level="WARNING")
    
    def send_position_closed_alert(
        self,
        symbol: str,
        side: str,
        quantity: float,
        entry_price: float,
        exit_price: float,
        pnl: float,
        asset_type: str = "CRYPTO"
    ) -> bool:
        """
        Send alert when position is closed.
        
        Args:
            symbol: Trading symbol
            side: LONG or SHORT
            quantity: Position quantity
            entry_price: Entry price
            exit_price: Exit price
            pnl: P&L amount
            asset_type: CRYPTO or EQUITY
        
        Returns: True if alert sent
        """
        pnl_pct = ((exit_price - entry_price) / entry_price) * 100 if side == "LONG" else ((entry_price - exit_price) / entry_price) * 100
        emoji = "✅" if pnl >= 0 else "❌"
        
        message = f"""{emoji} <b>Position Closed</b>

<b>Asset Type</b>: {asset_type}
<b>Symbol</b>: {symbol}
<b>Side</b>: {side}
<b>Quantity</b>: {quantity:.6f}
<b>Entry Price</b>: ₹{entry_price:.2f}
<b>Exit Price</b>: ₹{exit_price:.2f}
<b>P&L</b>: ₹{pnl:.2f} ({pnl_pct:+.2f}%)

⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
        
        alert_id = f"close:{symbol}"
        return self.send_alert(message, level="TRADE", alert_id=alert_id)
    
    def send_status_alert(
        self,
        status: str,
        details: str = None,
        metrics: Dict = None
    ) -> bool:
        """
        Send status/performance alert.
        
        Args:
            status: Status message (e.g., "Daily Report", "Strategy Started")
            details: Additional details
            metrics: Dict of performance metrics
        
        Returns: True if alert sent
        """
        metrics_str = ""
        if metrics:
            metrics_str = "\n".join([f"• {k}: {v}" for k, v in metrics.items()])
        
        message = f"""📊 <b>{status}</b>

{f"{details}" if details else ""}
{f"<b>Metrics</b>:\n{metrics_str}" if metrics_str else ""}

⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
        
        alert_id = f"status:{status}"
        return self.send_alert(message, level="INFO", alert_id=alert_id)
    
    def send_alert(
        self, 
        message: str, 
        level: str = "INFO",
        alert_id: str = None
    ) -> bool:
        """
        Send alert through all configured channels.
        Implements rate limiting to prevent spam.
        
        Args:
            message: Alert message
            level: Alert level (TRADE, ERROR, WARNING, INFO)
            alert_id: Unique identifier for rate limiting
        
        Returns: True if alert was sent, False if rate-limited
        """
        # Check if configured alert level
        if level not in self.config.TELEGRAM_ALERT_LEVELS:
            logger.debug(f"[ALERT] Alert level {level} not in configured levels")
            return False
        
        # Check rate limiting (except for errors and warnings)
        if alert_id and level not in ["ERROR", "WARNING"]:
            if self._is_rate_limited(alert_id):
                logger.debug(f"[ALERT] Rate-limited: {alert_id}")
                self._alert_counter[alert_id] += 1
                return False
        
        # Send alert
        return self._send_alert_to_channels(message, level)
    
    def _send_alert_to_channels(self, message: str, level: str) -> bool:
        """
        Actually send the alert through all configured channels.
        
        Args:
            message: Alert message
            level: Alert level for logging
        
        Returns: True if sent successfully
        """
        if not self.config.TELEGRAM_ENABLED:
            logger.debug(f"[ALERT] Telegram disabled, skipping alert")
            return False
        
        try:
            # Send via existing telegram_service
            # Map alert level to module name for logging
            module = f"alert/{level.lower()}"
            telegram_service.send_telegram_message(module, message)
            logger.info(f"[ALERT] ✅ Sent via Telegram: {level}")
            return True
        
        except Exception as e:
            logger.error(f"[ALERT] ❌ Failed to send alert: {e}")
            return False
    
    def _is_rate_limited(self, alert_id: str) -> bool:
        """
        Check if alert is rate-limited.
        
        Args:
            alert_id: Unique alert identifier
        
        Returns: True if rate-limited, False if okay to send
        """
        last_alert = self._alert_cooldowns.get(alert_id)
        
        if last_alert is None:
            # First alert, update cooldown and allow
            self._alert_cooldowns[alert_id] = datetime.now()
            return False
        
        time_since_last = (datetime.now() - last_alert).total_seconds()
        is_limited = time_since_last < self.config.ALERT_COOLDOWN_SECONDS
        
        if not is_limited:
            # Update cooldown for next check
            self._alert_cooldowns[alert_id] = datetime.now()
        
        return is_limited
    
    def get_alert_stats(self) -> Dict:
        """Get alert statistics for monitoring."""
        return {
            "total_rate_limited": sum(self._alert_counter.values()),
            "cooldowns_active": len(self._alert_cooldowns),
            "alert_ids": list(self._alert_counter.keys())
        }
    
    def reset_cooldowns(self):
        """Reset all cooldowns (useful for testing)."""
        self._alert_cooldowns.clear()
        self._alert_counter.clear()
        logger.info("[ALERT] All cooldowns reset")
