# run.py

import sys
import os
import logging
import signal
import atexit
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from app.crypto.crypto_scheduler import start_crypto_scheduler, stop_crypto_scheduler

# Setup logging
log_dir = os.path.join(os.path.dirname(__file__), "app/logs/run")
os.makedirs(log_dir, exist_ok=True)

log_filename = os.path.join(log_dir, f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Global app instance
app = None
cleanup_done = False


def cleanup():
    """Cleanup on exit."""
    global cleanup_done
    
    if cleanup_done:
        return
    
    cleanup_done = True
    logger.info("[CLEANUP] Starting cleanup...")
    
    try:
        logger.info("[CLEANUP] Stopping crypto scheduler...")
        stop_crypto_scheduler()
    except Exception as e:
        logger.error(f"[ERROR] Error stopping crypto: {e}")

    
    logger.info("[OK] Cleanup complete")


def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully."""
    logger.info("\n" + "="*70)
    logger.info("[SHUTDOWN] Ctrl+C detected - Shutting down gracefully...")
    logger.info("="*70)
    cleanup()
    sys.exit(0)


def main():
    """Main entry point."""
    global app

    # Register cleanup handlers
    signal.signal(signal.SIGINT, signal_handler)
    atexit.register(cleanup)
    
    try:
        # Initialize Flask app
        app = create_app('prod')
       
        try:
            start_crypto_scheduler()
        except Exception as e:
            logger.error(f"[FATAL] Crypto scheduler failed: {e}")
            raise
        
 
        
        # Run Flask app
        app.run(
            host="0.0.0.0",
            port=8080,
            debug=False,
            use_reloader=False,
            threaded=True
        )
    
    except KeyboardInterrupt:
        logger.info("\n[INTERRUPT] Keyboard interrupt received")
        cleanup()
    except Exception as e:
        logger.error(f"[FATAL] Fatal error: {e}")
        logger.exception(e)
        cleanup()
        sys.exit(1)


if __name__ == "__main__":
    main()
