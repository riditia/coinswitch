# app/crypto/crypto_scheduler.py

import logging
import threading
import time
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import time as dtime, datetime
import pytz

logger = logging.getLogger(__name__)

# Timezone
tz = pytz.timezone("Asia/Kolkata")

# Global instances
scheduler = None
trading_service = None
trading_thread = None
service_lock = threading.Lock()


def start_crypto_scheduler():
    """Start crypto trading scheduler with market hours check."""
    global scheduler, trading_service, trading_thread
    
    logger.info("="*70)
    logger.info("[CRYPTO] Initializing Crypto Trading Scheduler")
    logger.info("="*70)
    
    try:
        # Import here to avoid circular imports
        from app.crypto.services.live_trading_service import LiveTradingService
        
        # Initialize scheduler with timezone
        scheduler = BackgroundScheduler(timezone=tz)
        
        # Initialize trading service
        trading_service = LiveTradingService(
            symbol='ETH-USD',
            interval='1h',
            capital_pct=0.25,
            sma_length=26,
            adx_threshold=20,
            adx_length=9,
            max_retries=3,
            retry_delay=5
        )
        
        def run_trading_task():
            """Scheduled task to manage trading service."""
            global trading_thread, trading_service
            
            with service_lock:
                try:
                    now = datetime.now(tz).time()
                    market_open_time = dtime(00, 00)
                    market_close_time = dtime(23, 59)
                    
                    is_market_hours = market_open_time <= now <= market_close_time
                    
                    if is_market_hours:
                        logger.info(f"[CRYPTO] Market hours check: {now} - TRADING ALLOWED")
                        
                        if trading_service and not trading_service.is_running:
                            logger.info("[CRYPTO] Starting trading service...")
                            
                            # Check if thread exists and is alive
                            if trading_thread is None or not trading_thread.is_alive():
                                trading_thread = threading.Thread(
                                    target=trading_service.run_loop,
                                    kwargs={'check_interval': 300},
                                    daemon=True,
                                    name='CryptoTradingThread'
                                )
                                trading_thread.start()
                                logger.info("[OK] Trading thread started")
                            else:
                                logger.info("[INFO] Trading thread already running")
                    
                    else:
                        logger.info(f"[CRYPTO] Market hours check: {now} - MARKET CLOSED")
                        
                        if trading_service and trading_service.is_running:
                            logger.info("[CRYPTO] Stopping trading service (market closed)...")
                            trading_service.stop()
                            
                            # Wait for thread to finish
                            if trading_thread and trading_thread.is_alive():
                                trading_thread.join(timeout=10)
                                logger.info("[OK] Trading thread stopped")
                
                except Exception as e:
                    logger.error(f"[ERROR] Error in trading task: {e}")
                    logger.exception(e)
        
        # Schedule trading task
        scheduler.add_job(
            run_trading_task,
            "interval",
            minutes=60,
            id='crypto_trading_task',
            name='Crypto Trading Task',
            misfire_grace_time=30
        )
        
        # Also run immediately on startup
        try:
            run_trading_task()
        except Exception as e:
            logger.error(f"[ERROR] Initial task run failed: {e}")
        
        # Start scheduler
        scheduler.start()
        
        logger.info("[OK] Crypto scheduler started successfully")
        logger.info(f"[OK] Trading service: {trading_service.symbol}")
        logger.info(f"[OK] Strategy: SMA={trading_service.sma_length}, ADX={trading_service.adx_threshold}")
        logger.info("[OK] Market hours: 06:00 - 23:59 (Asia/Kolkata)")
        logger.info("[OK] Task interval: Every 60 minutes")
        logger.info("="*70)
        
        return scheduler
    
    except Exception as e:
        logger.error(f"[FATAL] Failed to start crypto scheduler: {e}")
        logger.exception(e)
        raise


def stop_crypto_scheduler():
    """Stop crypto trading scheduler and service gracefully."""
    global scheduler, trading_service, trading_thread
    
    try:
        logger.info("[CRYPTO] Stopping crypto scheduler...")
        
        with service_lock:
            # Stop trading service
            if trading_service:
                if trading_service.is_running:
                    logger.info("[CRYPTO] Stopping trading service...")
                    trading_service.stop()
                    
                    # Wait for thread to finish
                    if trading_thread and trading_thread.is_alive():
                        logger.info("[INFO] Waiting for trading thread to finish...")
                        trading_thread.join(timeout=15)
                        logger.info("[OK] Trading thread stopped")
            
            # Shutdown scheduler
            if scheduler:
                scheduler.shutdown(wait=True)
                logger.info("[OK] Scheduler shutdown complete")
        
        logger.info("="*70)
    
    except Exception as e:
        logger.error(f"[ERROR] Error stopping crypto scheduler: {e}")
        logger.exception(e)


def get_crypto_service():
    """Get the crypto trading service instance."""
    global trading_service
    return trading_service


def get_crypto_scheduler():
    """Get the crypto scheduler instance."""
    global scheduler
    return scheduler
