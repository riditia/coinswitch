# app/crypto/models.py
"""
Database models for Crypto Trading System
"""

from app.extensions import db
from datetime import datetime
import json


class CryptoOrderLog(db.Model):
    """Crypto order execution logs for audit trail."""
    
    __tablename__ = 'crypto_order_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.String(100), nullable=True, index=True)
    symbol = db.Column(db.String(20), nullable=False, index=True)
    transaction_type = db.Column(db.String(10), nullable=False)  # BUY/SELL
    quantity = db.Column(db.Float, nullable=False)
    price = db.Column(db.Float, nullable=True)
    leverage = db.Column(db.Integer, default=1)
    margin_mode = db.Column(db.String(20), default='ISOLATED')
    order_type = db.Column(db.String(20), default='MARKET')  # MARKET/LIMIT
    status = db.Column(db.String(50), default='pending', index=True)  # pending/filled/cancelled/failed
    exchange = db.Column(db.String(50), default='EXCHANGE_2')
    raw_response = db.Column(db.JSON)
    error_message = db.Column(db.Text, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<CryptoOrderLog {self.order_id} {self.symbol} {self.transaction_type}>'


class CryptoPosition(db.Model):
    """Crypto open positions tracking."""
    
    __tablename__ = 'crypto_positions'
    
    id = db.Column(db.Integer, primary_key=True)
    symbol = db.Column(db.String(20), nullable=False, unique=True, index=True)
    side = db.Column(db.String(10), nullable=False)  # LONG/SHORT
    quantity = db.Column(db.Float, nullable=False)
    entry_price = db.Column(db.Float, nullable=False)
    entry_time = db.Column(db.DateTime, nullable=False)
    current_price = db.Column(db.Float, nullable=True)
    unrealized_pnl = db.Column(db.Float, default=0)
    leverage = db.Column(db.Integer, default=1)
    margin_used = db.Column(db.Float, nullable=True)
    exchange = db.Column(db.String(50), default='EXCHANGE_2')
    
    # Stop loss and take profit
    stop_loss_price = db.Column(db.Float, nullable=True)
    take_profit_price = db.Column(db.Float, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<CryptoPosition {self.symbol} {self.side} {self.quantity}>'


class CryptoTrade(db.Model):
    """Completed crypto trades with full lifecycle."""
    
    __tablename__ = 'crypto_trades'
    
    id = db.Column(db.Integer, primary_key=True)
    symbol = db.Column(db.String(20), nullable=False, index=True)
    entry_order_id = db.Column(db.String(100), nullable=True)
    exit_order_id = db.Column(db.String(100), nullable=True)
    
    # Entry details
    entry_side = db.Column(db.String(10), nullable=False)  # BUY/SELL
    entry_quantity = db.Column(db.Float, nullable=False)
    entry_price = db.Column(db.Float, nullable=False)
    entry_time = db.Column(db.DateTime, nullable=False)
    
    # Exit details
    exit_side = db.Column(db.String(10), nullable=True)  # BUY/SELL (opposite of entry)
    exit_quantity = db.Column(db.Float, nullable=True)
    exit_price = db.Column(db.Float, nullable=True)
    exit_time = db.Column(db.DateTime, nullable=True)
    
    # P&L calculation
    realized_pnl = db.Column(db.Float, nullable=True)
    pnl_percentage = db.Column(db.Float, nullable=True)
    
    # Trading parameters
    leverage = db.Column(db.Integer, default=1)
    strategy_name = db.Column(db.String(50), default='SMA_ADX')
    
    # Status
    status = db.Column(db.String(50), default='open')  # open/closed
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    closed_at = db.Column(db.DateTime, nullable=True)
    
    def calculate_pnl(self):
        """Calculate P&L if trade is closed."""
        if self.exit_price and self.status == 'closed':
            if self.entry_side == 'BUY':
                self.realized_pnl = (self.exit_price - self.entry_price) * self.entry_quantity
                self.pnl_percentage = ((self.exit_price - self.entry_price) / self.entry_price) * 100
            else:  # SELL
                self.realized_pnl = (self.entry_price - self.exit_price) * self.entry_quantity
                self.pnl_percentage = ((self.entry_price - self.exit_price) / self.entry_price) * 100
    
    def __repr__(self):
        return f'<CryptoTrade {self.symbol} {self.entry_side} {self.status}>'


class CryptoPerformanceMetrics(db.Model):
    """Daily performance metrics for crypto trading."""
    
    __tablename__ = 'crypto_performance_metrics'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, unique=True, index=True)
    
    # Daily P&L
    daily_pnl = db.Column(db.Float, default=0)
    daily_pnl_percentage = db.Column(db.Float, default=0)
    
    # Trade statistics
    total_trades = db.Column(db.Integer, default=0)
    winning_trades = db.Column(db.Integer, default=0)
    losing_trades = db.Column(db.Integer, default=0)
    win_rate = db.Column(db.Float, default=0)
    
    # Metrics
    gross_profit = db.Column(db.Float, default=0)
    gross_loss = db.Column(db.Float, default=0)
    profit_factor = db.Column(db.Float, default=0)
    
    # Risk metrics
    max_drawdown = db.Column(db.Float, default=0)
    sharpe_ratio = db.Column(db.Float, nullable=True)
    
    # Account
    starting_balance = db.Column(db.Float, nullable=True)
    ending_balance = db.Column(db.Float, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<CryptoPerformanceMetrics {self.date} P&L: {self.daily_pnl_percentage}%>'
