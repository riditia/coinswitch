# TEST_CODE/check_symbols.py

import sys
import os
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.insert(0, project_root)

from app import create_app
from app.crypto.brokers.coinswitch import CryptoBroker

app = create_app('prod')
app.app_context().push()

broker = CryptoBroker()

print("\n" + "="*70)
print("CHECKING AVAILABLE COINS & EXCHANGES")
print("="*70 + "\n")

# Try different exchanges
exchanges = ['coinswitchx', 'wazirx', 'c2c1', 'c2c2']

for exchange in exchanges:
    print(f"\n[{exchange.upper()}]")
    print("-" * 70)
    
    try:
        # This endpoint should list available coins
        response = broker._make_request('GET', '/trade/api/v2/coins', {'exchange': exchange})
        
        if 'data' in response and exchange in response['data']:
            coins = response['data'][exchange]
            print(f"Available pairs: {len(coins)}")
            
            # Show ETH pairs
            eth_pairs = [c for c in coins if 'ETH' in c.upper()]
            if eth_pairs:
                print(f"ETH pairs: {eth_pairs}")
            else:
                print("No ETH pairs found")
                
            # Show first 10
            print(f"Sample pairs: {coins[:10]}")
        else:
            print(f"Response: {response}")
    
    except Exception as e:
        print(f"Error: {e}")

print("\n" + "="*70)
