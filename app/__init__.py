# app/__init__.py
import os
from flask import Flask, render_template, jsonify
from app.config import config_by_name, get_config
from app.extensions import db, migrate
from app.shared.logger_service import setup_logging
from app.shared.telegram_service import init_telegram_service
from app.crypto.routes.health_routes import health_bp


def create_app(config_name=None):
    """Application factory pattern for Flask app creation."""
    app = Flask(__name__)


    # Choose configuration based on environment variable or default to 'dev'
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'dev')
    
    # Load configuration
    config_class = config_by_name.get(config_name)
    if not config_class:
        raise ValueError(f"Unknown config: {config_name}")
    
    app.config.from_object(config_class)
    
    # Initialize logging first (so validation logs are captured)
    setup_logging(app)
    
    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    init_telegram_service(app)
    
    # ===== IMPORT ALL MODELS (CRITICAL FOR MIGRATIONS!) =====
    with app.app_context():
        # Import crypto models
        from app.crypto.models import (
            CryptoOrderLog, CryptoPosition, CryptoTrade, CryptoPerformanceMetrics
        )
        
        # Import shared models
        from app.shared.models import Alert, SystemLog
        
        app.logger.info("[OK] All database models imported for migrations")
        
        # Validate configurations (only in production, warn in dev)
        _validate_configurations(app, config_class, config_name)
    
    # Register Blueprints
    _register_blueprints(app)
    
    # Register error handlers
    _register_error_handlers(app)
    
    app.logger.info(f"[OK] Flask app initialized in {config_name} mode")
    
    return app



def _validate_configurations(app, config_class, env):
    """Validate crypto configurations."""
    
    # Crypto validation
    try:
        config_class.validate_crypto_config()
        app.logger.info("[OK] Crypto (CoinSwitch) configuration validated")
    except ValueError as e:
        if env == 'prod':
            app.logger.error(f"[ERROR] Crypto config error: {e}")
            raise  # Fail hard in production
        else:
            app.logger.warning(f"[WARN] Crypto config incomplete: {e}")
    except AttributeError:
        app.logger.warning("[WARN] Crypto config validation method not found")




def _register_blueprints(app):
    """Register all application blueprints."""
    
    # Import blueprints
    from app.routes.home import home_bp
    from app.routes.status import status_bp
    
    # Crypto blueprints
    from app.crypto.routes.routes import crypto_bp
    
    # Register all blueprints
    blueprints = [
        ('home_bp', home_bp),
        ('status_bp', status_bp),
        ('crypto_bp', crypto_bp),
        ('health_bp', health_bp),
    ]
    
    for name, bp in blueprints:
        try:
            app.register_blueprint(bp)
            app.logger.info(f"[OK] Registered {name}")
        except Exception as e:
            app.logger.error(f"[ERROR] Failed to register {name}: {e}")
            if app.config['FLASK_ENV'] == 'prod':
                raise



def _register_error_handlers(app):
    """Register custom error handlers."""
    
    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 errors."""
        return jsonify({
            "error": "Not Found",
            "message": "The requested resource was not found"
        }), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors."""
        app.logger.error(f"Internal server error: {error}")
        db.session.rollback()
        return jsonify({
            "error": "Internal Server Error",
            "message": "An unexpected error occurred"
        }), 500
    
    @app.errorhandler(ValueError)
    def value_error(error):
        """Handle ValueError exceptions."""
        return jsonify({
            "error": "Invalid Value",
            "message": str(error)
        }), 400
