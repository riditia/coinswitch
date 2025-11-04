from app import create_app, db
from app.crypto.models import CryptoOrderLog, CryptoPosition, CryptoTrade, CryptoPerformanceMetrics
from app.shared.models import Alert, SystemLog

app = create_app('dev')

with app.app_context():
    # List all tables
    inspector = db.inspect(db.engine)
    tables = inspector.get_table_names()
    print("✅ Tables created:")
    for table in tables:
        print(f"   • {table}")
