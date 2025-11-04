# test_coinswitch_candles.py

import sys
import os

# Go UP one directory level to project root
# If file is in TEST_CODE/, we need to go to parent directory
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)  # ← Goes UP one level

sys.path.insert(0, project_root)

print(f"[DEBUG] Script location: {script_dir}")
print(f"[DEBUG] Project root: {project_root}")
print(f"[DEBUG] Python path[0]: {sys.path[0]}\n")

try:
    from app import create_app
    from app.crypto.brokers.coinswitch import CryptoBroker
    import time
    
    app = create_app('prod')
    app.app_context().push()
    
    broker = CryptoBroker()
    
    print("="*70)
    print("TESTING COINSWITCH CANDLES API")
    print("="*70 + "\n")
    
    symbol = 'ETH/USDT'
    interval = 60
    exchange = 'c2c2'
    
    end_time = int(time.time() * 1000)
    start_time = end_time - (100 * 60 * 60 * 1000)
    
    print(f"[TEST] Fetching candles:")
    print(f"  Symbol: {symbol}")
    print(f"  Interval: {interval} minutes")
    print(f"  Exchange: {exchange}\n")
    
    candles = broker.get_candles(
        symbol=symbol,
        interval=interval,
        start_time=start_time,
        end_time=end_time,
        exchange=exchange
    )
    
    if candles and len(candles) > 0:
        print(f"[OK] SUCCESS! Got {len(candles)} candles\n")
        
        print("Last 5 Candles:")
        print("-" * 70)
        for i, candle in enumerate(candles[-5:], 1):
            print(f"{i}. Open: {candle.get('o', 'N/A')}, "
                  f"High: {candle.get('h', 'N/A')}, "
                  f"Low: {candle.get('l', 'N/A')}, "
                  f"Close: {candle.get('c', 'N/A')}")
        
        print("\n[OK] Candles API is working!")
    else:
        print("[ERROR] No candles returned")

except ImportError as e:
    print(f"[ERROR] Import failed: {e}")
    print(f"\nDebug info:")
    print(f"  Script in: {script_dir}")
    print(f"  Looking for app in: {project_root}")
    print(f"  Check if exists: {os.path.exists(os.path.join(project_root, 'app'))}")

except Exception as e:
    print(f"[ERROR] {e}")
    import traceback
    traceback.print_exc()
