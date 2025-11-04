# debug_balance.py

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from app.crypto.brokers.coinswitch import CryptoBroker
import json

app = create_app('prod')
app.app_context().push()

broker = CryptoBroker()

print("\n" + "="*70)
print("BALANCE API DEBUG")
print("="*70 + "\n")

# Test 1: Raw API call
print("[TEST 1] Getting account balance...")
balance = broker.get_account_balance()

print(f"Response type: {type(balance)}")
print(f"\nRaw response:")
print(json.dumps(balance, indent=2, default=str))

# Test 2: Parse balance
print("\n" + "="*70)
print("[TEST 2] Parsing balance...")
print("="*70 + "\n")

try:
    if balance and 'data' in balance:
        data = balance['data']
        print(f"✅ 'data' key found")
        
        if 'base_asset_balances' in data:
            print(f"✅ 'base_asset_balances' found: {len(data['base_asset_balances'])} items")
            
            for i, asset in enumerate(data['base_asset_balances']):
                print(f"\n  Asset {i}: {asset.get('base_asset')}")
                balances = asset.get('balances', {})
                print(f"    Total: {balances.get('total_balance')}")
                print(f"    Available: {balances.get('total_available_balance')}")
        else:
            print(f"❌ 'base_asset_balances' NOT found")
            print(f"Available keys: {list(data.keys())}")
    else:
        print(f"❌ 'data' key NOT found")
        print(f"Available keys: {list(balance.keys()) if isinstance(balance, dict) else 'Not a dict'}")

except Exception as e:
    print(f"❌ Error parsing: {e}")
    print(f"Exception type: {type(e)}")

print("\n" + "="*70)
