# TEST_CODE/debug_timestamps.py

import sys
import os
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.insert(0, project_root)

from app import create_app
from app.crypto.brokers.coinswitch import CryptoBroker
import time
from datetime import datetime
import pytz

app = create_app('prod')
app.app_context().push()

broker = CryptoBroker()

tz = pytz.timezone('Asia/Kolkata')

print("\n" + "="*70)
print("TIMESTAMP DEBUGGING")
print("="*70 + "\n")

# Current time
now_ms = int(time.time() * 1000)
now_utc = datetime.utcfromtimestamp(now_ms / 1000)
now_ist = datetime.fromtimestamp(now_ms / 1000, tz)

print(f"Current time (UTC): {now_utc}")
print(f"Current time (IST): {now_ist}")
print(f"Current time (ms):  {now_ms}\n")

# Fetch candles
end_time = now_ms
start_time = end_time - (5 * 60 * 60 * 1000)  # Last 5 hours

print(f"Fetching from: {datetime.fromtimestamp(start_time/1000, tz)} IST")
print(f"Fetching to:   {datetime.fromtimestamp(end_time/1000, tz)} IST\n")

candles = broker.get_candles(
    symbol='ETH/USDT',
    interval=60,
    start_time=start_time,
    end_time=end_time,
    exchange='c2c2'
)

if candles:
    print(f"Fetched {len(candles)} candles\n")
    
    print("LAST 3 CANDLES:")
    print("-" * 70)
    for i, candle in enumerate(candles[-3:], 1):
        close_time_ms = int(candle['close_time'])
        close_time = datetime.fromtimestamp(close_time_ms/1000, tz)
        price = float(candle['c'])
        
        print(f"\nCandle {i}:")
        print(f"  Close Time (ms): {close_time_ms}")
        print(f"  Close Time (IST): {close_time}")
        print(f"  Close Price: ${price:,.2f}")
    
    print("\n" + "-" * 70)
    print("COMPARE WITH:")
    print("  1. Open CoinSwitch chart")
    print("  2. Hover over the last candle")
    print("  3. Check the time and price")
    print("  4. Does it match the API data above?")
else:
    print("No candles returned!")

print("\n" + "="*70)
