# TEST_CODE/check_exchange.py

import sys
import os
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.insert(0, project_root)

from app import create_app
from app.crypto.brokers.coinswitch import CryptoBroker
import time

app = create_app('prod')
app.app_context().push()

broker = CryptoBroker()

print("\n" + "="*70)
print("COMPARING PRICES ACROSS EXCHANGES")
print("="*70 + "\n")

end_time = int(time.time() * 1000)
start_time = end_time - (5 * 60 * 60 * 1000)  # Last 5 hours

exchanges = ['coinswitchx', 'wazirx', 'c2c1', 'c2c2']
symbols = [
    ('ETH/USDT', ['coinswitchx', 'c2c2']),
    ('ETH/INR', ['wazirx']),
]

for symbol, exch_list in symbols:
    print(f"\n{symbol}")
    print("-" * 70)
    
    for exchange in exch_list:
        try:
            candles = broker.get_candles(
                symbol=symbol,
                interval=60,
                start_time=start_time,
                end_time=end_time,
                exchange=exchange
            )
            
            if candles and len(candles) > 0:
                # Get last candle
                last_candle = candles[-1]
                price = float(last_candle['c'])
                volume = float(last_candle['volume'])
                
                print(f"  {exchange:<15} - Close: ${price:>10.2f}, Volume: {volume:>15.2f}")
            else:
                print(f"  {exchange:<15} - No data")
        
        except Exception as e:
            print(f"  {exchange:<15} - Error: {str(e)[:50]}")

print("\n" + "="*70)
print("NOTES:")
print("  - Pick the exchange that matches your TradingView chart")
print("  - Use that exchange in your live_trading_service.py")
print("="*70 + "\n")
