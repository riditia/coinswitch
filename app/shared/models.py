# app/shared/models.py
"""
Shared Database Models for both Crypto and Equity
"""

from app.extensions import db
from datetime import datetime
import json


class Alert(db.Model):
    """Alert history for audit trail."""
    
    __tablename__ = 'alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    alert_type = db.Column(db.String(50), nullable=False, index=True)  # TRADE, ERROR, WARNING, INFO
    symbol = db.Column(db.String(20), nullable=True, index=True)
    asset_type = db.Column(db.String(10), nullable=True)  # CRYPTO, EQUITY
    message = db.Column(db.Text, nullable=False)
    sent_via = db.Column(db.String(50), default='telegram')
    status = db.Column(db.String(20), default='sent')  # sent, failed, rate_limited
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    def __repr__(self):
        return f'<Alert {self.alert_type} {self.symbol}>'


class SystemLog(db.Model):
    """System-wide event logs."""
    
    __tablename__ = 'system_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    event_type = db.Column(db.String(50), nullable=False)  # START, STOP, ERROR, WARNING, INFO
    module = db.Column(db.String(50), nullable=False)  # crypto, equity, webhook, etc.
    message = db.Column(db.Text, nullable=False)
    details = db.Column(db.JSON, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    def __repr__(self):
        return f'<SystemLog {self.module} {self.event_type}>'
