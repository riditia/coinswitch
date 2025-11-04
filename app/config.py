# app/config.py
"""
Centralized configuration for Crypto + Equity Trading System
Reads from .env and validates all required parameters
"""

import os
from dotenv import load_dotenv


# Explicit path to .env at project root
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ENV_PATH = os.path.join(BASE_DIR, '.env')
load_dotenv(dotenv_path=ENV_PATH)


class Config:
    """Base configuration (common to all environments)."""
    
    # ===== WEBHOOK SETTINGS =====
    WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
    WEBHOOK_TIMEOUT_SECONDS = int(os.getenv("WEBHOOK_TIMEOUT_SECONDS", "300"))
    
    # ===== CRYPTO (COINSWITCH) SETTINGS =====
    COINSWITCH_BASE_URL = os.getenv("COINSWITCH_BASE_URL", "https://coinswitch.co")
    COINSWITCH_API_KEY = os.getenv("COINSWITCH_API_KEY")
    COINSWITCH_SECRET_KEY = os.getenv("COINSWITCH_SECRET_KEY")
    COINSWITCH_CLIENT_ID = os.getenv("COINSWITCH_CLIENT_ID", "")
    COINSWITCH_REQUEST_TIMEOUT = int(os.getenv("COINSWITCH_REQUEST_TIMEOUT", "15"))
    
    # ===== CRYPTO RISK MANAGEMENT =====
    CRYPTO_MAX_LEVERAGE = int(os.getenv("CRYPTO_MAX_LEVERAGE", "10"))
    CRYPTO_INITIAL_LEVERAGE = int(os.getenv("CRYPTO_INITIAL_LEVERAGE", "5"))
    CRYPTO_MAX_POSITION_SIZE = float(os.getenv("CRYPTO_MAX_POSITION_SIZE", "0.20"))
    CRYPTO_MAX_CONCURRENT_POSITIONS = int(os.getenv("CRYPTO_MAX_CONCURRENT_POSITIONS", "3"))
    CRYPTO_DAILY_LOSS_LIMIT = float(os.getenv("CRYPTO_DAILY_LOSS_LIMIT", "0.05"))  # 5% of equity
    CRYPTO_MAX_DRAWDOWN = float(os.getenv("CRYPTO_MAX_DRAWDOWN", "0.10"))  # 10% from peak
    CRYPTO_MIN_MARGIN_BUFFER = float(os.getenv("CRYPTO_MIN_MARGIN_BUFFER", "0.20"))  # 20% extra margin
    CRYPTO_DEFAULT_MARGIN_MODE = os.getenv("CRYPTO_DEFAULT_MARGIN_MODE", "ISOLATED")
    CRYPTO_DEFAULT_EXCHANGE = os.getenv("CRYPTO_DEFAULT_EXCHANGE", "EXCHANGE_2")
    CRYPTO_API_RETRY_ATTEMPTS = int(os.getenv("CRYPTO_API_RETRY_ATTEMPTS", "3"))
    CRYPTO_API_RETRY_DELAY = int(os.getenv("CRYPTO_API_RETRY_DELAY", "2"))
    
    # ===== CRYPTO STRATEGY SETTINGS =====
    CRYPTO_STRATEGY_SYMBOL = os.getenv("CRYPTO_STRATEGY_SYMBOL", "ETH-USD")
    CRYPTO_STRATEGY_INTERVAL = os.getenv("CRYPTO_STRATEGY_INTERVAL", "1h")
    CRYPTO_STRATEGY_CAPITAL_PCT = float(os.getenv("CRYPTO_STRATEGY_CAPITAL_PCT", "0.25"))
    CRYPTO_STRATEGY_SMA_LENGTH = int(os.getenv("CRYPTO_STRATEGY_SMA_LENGTH", "26"))
    CRYPTO_STRATEGY_ADX_THRESHOLD = int(os.getenv("CRYPTO_STRATEGY_ADX_THRESHOLD", "20"))
    CRYPTO_STRATEGY_ADX_LENGTH = int(os.getenv("CRYPTO_STRATEGY_ADX_LENGTH", "9"))
    CRYPTO_STRATEGY_CHECK_INTERVAL = int(os.getenv("CRYPTO_STRATEGY_CHECK_INTERVAL", "300"))
    
    # ===== EQUITY (DHAN) SETTINGS =====
    DHAN_ACCESS_TOKEN = os.getenv("DHAN_ACCESS_TOKEN")
    DHAN_CLIENT_ID = os.getenv("DHAN_CLIENT_ID")
    DHAN_BASE_URL = os.getenv("DHAN_BASE_URL", "https://api.dhan.co")
    DHAN_REQUEST_TIMEOUT = int(os.getenv("DHAN_REQUEST_TIMEOUT", "15"))
    
    # ===== EQUITY RISK MANAGEMENT =====
    EQUITY_MAX_LEVERAGE = float(os.getenv("EQUITY_MAX_LEVERAGE", "1.0"))
    EQUITY_INITIAL_LEVERAGE = float(os.getenv("EQUITY_INITIAL_LEVERAGE", "1.0"))
    EQUITY_MAX_POSITION_SIZE = float(os.getenv("EQUITY_MAX_POSITION_SIZE", "0.20"))
    EQUITY_MAX_CONCURRENT_POSITIONS = int(os.getenv("EQUITY_MAX_CONCURRENT_POSITIONS", "5"))
    EQUITY_DAILY_LOSS_LIMIT = float(os.getenv("EQUITY_DAILY_LOSS_LIMIT", "0.03"))  # 3% of equity
    EQUITY_MAX_DRAWDOWN = float(os.getenv("EQUITY_MAX_DRAWDOWN", "0.08"))  # 8% from peak
    EQUITY_API_RETRY_ATTEMPTS = int(os.getenv("EQUITY_API_RETRY_ATTEMPTS", "3"))
    EQUITY_API_RETRY_DELAY = int(os.getenv("EQUITY_API_RETRY_DELAY", "1"))
    
    # ===== EQUITY STRATEGY SETTINGS =====
    EQUITY_STRATEGY_SYMBOL = os.getenv("EQUITY_STRATEGY_SYMBOL", "RELIANCE")
    EQUITY_STRATEGY_INTERVAL = os.getenv("EQUITY_STRATEGY_INTERVAL", "15m")
    EQUITY_STRATEGY_CAPITAL_PCT = float(os.getenv("EQUITY_STRATEGY_CAPITAL_PCT", "0.15"))
    EQUITY_STRATEGY_CHECK_INTERVAL = int(os.getenv("EQUITY_STRATEGY_CHECK_INTERVAL", "60"))
    
    # ===== TELEGRAM SETTINGS =====
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
    TELEGRAM_ENABLED = os.getenv("TELEGRAM_ENABLED", "true").lower() == "true"
    TELEGRAM_ALERT_LEVELS = ["TRADE", "ERROR", "WARNING", "INFO"]  # Alert priority levels
    
    # ===== LOGGING =====
    LOG_DIR = os.path.join(BASE_DIR, "logs")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_MAX_BYTES = int(os.getenv("LOG_MAX_BYTES", "10485760"))  # 10MB
    LOG_BACKUP_COUNT = int(os.getenv("LOG_BACKUP_COUNT", "5"))
    
    # ===== DATABASE =====
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///trading.db")
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = os.getenv("SQLALCHEMY_ECHO", "false").lower() == "true"
    
    # ===== TIMEOUTS & LIMITS =====
    MARKET_HOURS_CHECK_INTERVAL = int(os.getenv("MARKET_HOURS_CHECK_INTERVAL", "3600"))  # 1 hour
    ALERT_COOLDOWN_SECONDS = int(os.getenv("ALERT_COOLDOWN_SECONDS", "60"))  # Prevent spam
    
    # ===== TIMEZONE =====
    TZ_NAME = os.getenv("TZ_NAME", "Asia/Kolkata")
    
    @classmethod
    def validate_crypto_config(cls) -> tuple:
        """
        Validate required crypto configuration.
        Returns: (is_valid, list_of_missing_keys)
        """
        required = {
            "COINSWITCH_API_KEY": cls.COINSWITCH_API_KEY,
            "COINSWITCH_SECRET_KEY": cls.COINSWITCH_SECRET_KEY,
            "COINSWITCH_BASE_URL": cls.COINSWITCH_BASE_URL,
        }
        missing = [key for key, value in required.items() if not value]
        return len(missing) == 0, missing
    
    @classmethod
    def validate_all_config(cls) -> tuple:
        """
        Validate all critical configuration.
        Returns: (is_valid, validation_report_dict)
        """
        report = {
            "crypto": {"valid": False, "missing": []},
            "webhook": cls.WEBHOOK_SECRET is not None,
            "telegram": cls.TELEGRAM_BOT_TOKEN is not None and cls.TELEGRAM_CHAT_ID is not None,
            "database": cls.DATABASE_URL is not None,
        }
        
        crypto_valid, crypto_missing = cls.validate_crypto_config()
        
        report["crypto"]["valid"] = crypto_valid
        report["crypto"]["missing"] = crypto_missing
        
        return (crypto_valid), report


class DevelopmentConfig(Config):
    """Development environment configuration."""
    DEBUG = True
    FLASK_ENV = 'development'
    LOG_LEVEL = "DEBUG"
    
    # Lower limits in dev for safety
    CRYPTO_MAX_LEVERAGE = int(os.getenv("CRYPTO_MAX_LEVERAGE", "2"))
    CRYPTO_INITIAL_LEVERAGE = int(os.getenv("CRYPTO_INITIAL_LEVERAGE", "1"))


class ProductionConfig(Config):
    """Production environment configuration."""
    DEBUG = False
    FLASK_ENV = 'production'
    LOG_LEVEL = "INFO"


class TestingConfig(Config):
    """Testing environment configuration."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    FLASK_ENV = 'testing'
    LOG_LEVEL = "WARNING"
    
    # Use test credentials
    COINSWITCH_API_KEY = "test_key"
    COINSWITCH_SECRET_KEY = "test_secret"
    DHAN_ACCESS_TOKEN = "test_token"
    DHAN_CLIENT_ID = "test_client"
    WEBHOOK_SECRET = "test_webhook_secret"


# Helper to select config based on ENV variable
config_by_name = {
    'dev': DevelopmentConfig,
    'prod': ProductionConfig,
    'test': TestingConfig
}


def get_config(env_name: str = None):
    """Get configuration based on environment."""
    if env_name is None:
        env_name = os.getenv('FLASK_ENV', 'dev')
    return config_by_name.get(env_name, DevelopmentConfig)
