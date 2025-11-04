# init_db.py (create this file in project root)

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from app.extensions import db
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

print("\n" + "="*70)
print("🗄️  INITIALIZING DATABASE")
print("="*70)

try:
    # Create Flask app
    logger.info("[INIT] Creating Flask app...")
    app = create_app('prod')
    
    # Create database tables
    logger.info("[INIT] Creating database tables...")
    with app.app_context():
        db.create_all()
    
    logger.info("[OK] Database initialized successfully")
    print("\n" + "="*70)
    print("✅ DATABASE SETUP COMPLETE")
    print("="*70)
    print("\nTables created:")
    print("  ✅ OrderLog (equity trades)")
    print("  ✅ CryptoOrderLog (crypto trades)")
    print("  ✅ Other models...")
    print("\nYou can now run: python run.py\n")

except Exception as e:
    logger.error(f"[ERROR] Database initialization failed: {e}")
    logger.exception(e)
    sys.exit(1)
