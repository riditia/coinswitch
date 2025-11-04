# TEST_CODE/debug_ticker.py

import sys
import os
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.insert(0, project_root)

from app import create_app
from app.crypto.brokers.coinswitch import CryptoBroker
import json

app = create_app('prod')
app.app_context().push()

broker = CryptoBroker()

print("\n" + "="*70)
print("DEBUG TICKER RESPONSE")
print("="*70 + "\n")

# Get raw response
params = {
    'exchange': 'c2c2',
    'symbol': 'ETH/USDT'
}

response = broker._make_request('GET', '/trade/api/v2/24hr/ticker', params)

print("RAW RESPONSE:")
print("-" * 70)
print(json.dumps(response, indent=2, default=str))

print("\n" + "-" * 70)
print("ANALYSIS:")
print("-" * 70)

if response:
    print(f"Response type: {type(response)}")
    print(f"Response keys: {response.keys() if isinstance(response, dict) else 'Not a dict'}")
    
    if 'data' in response:
        print(f"\n'data' type: {type(response['data'])}")
        print(f"'data' content: {response['data']}")
        
        # Check what's inside data
        if isinstance(response['data'], dict):
            for key, value in response['data'].items():
                print(f"\n  Key: {key}")
                print(f"  Type: {type(value)}")
                if isinstance(value, dict):
                    print(f"  Content: {json.dumps(value, indent=4, default=str)}")
                else:
                    print(f"  Value: {value}")

print("\n" + "="*70)
