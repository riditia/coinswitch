# TEST_CODE/check_live_price.py (UPDATED)

import sys
import os
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.insert(0, project_root)

from app import create_app
from app.crypto.brokers.coinswitch import CryptoBroker
from datetime import datetime
import pytz

app = create_app('prod')
app.app_context().push()

broker = CryptoBroker()
tz = pytz.timezone('Asia/Kolkata')

print("\n" + "="*70)
print("✅ LIVE PRICE CHECK (VERIFIED)")
print("="*70 + "\n")

current_time = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S IST")
print(f"Current Time: {current_time}\n")

# Get live ticker
ticker = broker.get_ticker(symbol='ETH/USDT', exchange='c2c2')

if ticker:
    print("LIVE TICKER DATA:")
    print("-" * 70)
    
    last_price = float(ticker.get('lastPrice', 0))
    bid_price = float(ticker.get('bidPrice', 0))
    ask_price = float(ticker.get('askPrice', 0))
    open_price = float(ticker.get('openPrice', 0))
    high_price = float(ticker.get('highPrice', 0))
    low_price = float(ticker.get('lowPrice', 0))
    pct_change = float(ticker.get('percentageChange', 0))
    base_volume = float(ticker.get('baseVolume', 0))
    
    print(f"  Current Price    : ${last_price:>12,.2f}")
    print(f"  Bid Price        : ${bid_price:>12,.2f}")
    print(f"  Ask Price        : ${ask_price:>12,.2f}")
    print(f"  24h Open         : ${open_price:>12,.2f}")
    print(f"  24h High         : ${high_price:>12,.2f}")
    print(f"  24h Low          : ${low_price:>12,.2f}")
    print(f"  24h Change       : {pct_change:>12,.2f}%")
    print(f"  24h Volume       : {base_volume:>15,.2f}")
    
    print("\n" + "-" * 70)
    print("✅ VERIFICATION:")
    print(f"  Current Price: ${last_price:,.2f}")
    print(f"  Exchange: c2c2 (Exchange 2 / Bybit)")
    print(f"  Symbol: ETH/USDT")
    print("\n  Compare this price with:")
    print("  1. CoinSwitch chart (should match)")
    print("  2. TradingView BYBIT:ETHUSDT (should match)")

else:
    print("[ERROR] Failed to fetch ticker data")

print("\n" + "="*70 + "\n")
