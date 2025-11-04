# test_balance_debug.py

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import logging
from app import create_app
from app.crypto.brokers.coinswitch import CryptoBroker

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = create_app('prod')
app.app_context().push()

broker = CryptoBroker()

print("\n" + "="*70)
print("BALANCE DEBUG")
print("="*70 + "\n")

balance = broker.get_account_balance()

print(f"Type: {type(balance)}")
print(f"Balance: {balance}\n")

# Try to extract
if balance and 'base_asset_balances' in balance:
    base = balance['base_asset_balances'][0]
    print(f"Base asset: {base.get('base_asset')}")
    print(f"Available: {base['balances'].get('total_available_balance')}")
elif balance and 'data' in balance:
    print(f"Has 'data' wrapper")
    data = balance['data']
    if 'base_asset_balances' in data:
        base = data['base_asset_balances'][0]
        print(f"Base asset: {base.get('base_asset')}")
        print(f"Available: {base['balances'].get('total_available_balance')}")

print("\n" + "="*70)
