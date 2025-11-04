# test_fake_signal.py

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from app.crypto.services.live_trading_service import LiveTradingService
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = create_app('prod')
app.app_context().push()

print("\n" + "="*70)
print("FAKE SIGNAL TEST - Order Execution")
print("="*70 + "\n")

# Initialize service
service = LiveTradingService(
    symbol='VIRTUALUSDT',
    interval='1h',
    capital_pct=1.0,
    sma_length=26,
    adx_threshold=20,
    adx_length=9
)

print("[INIT] LiveTradingService initialized")
print(f"[CONFIG] Symbol: {service.symbol}")
print(f"[CONFIG] Capital: {service.capital_pct*100}%\n")

# Test 1: Get balance
print("="*70)
print("[TEST 1] Testing balance fetch...")
print("="*70 + "\n")

balance = service.broker.get_account_balance()
print(f"Balance response: {balance}\n")

if balance and 'error' not in balance:
    available = service._extract_balance(balance)
    print(f"✅ Extracted balance: {available}")
    if available:
        to_use = available * service.capital_pct
        print(f"✅ Capital to use: {to_use}")
else:
    print(f"❌ Failed to get balance")

# Test 2: Fake BUY signal
print("\n" + "="*70)
print("[TEST 2] Testing BUY order execution...")
print("="*70 + "\n")

fake_price = 2450.50
print(f"Simulating BUY at ${fake_price}\n")

result = service.execute_trade('BUY', fake_price)

if result:
    print(f"✅ Order execution returned: {result}")
else:
    print(f"❌ Order execution failed or returned None")

# Test 3: Fake SELL signal
print("\n" + "="*70)
print("[TEST 3] Testing SELL order execution...")
print("="*70 + "\n")

fake_price_sell = 2460.50
print(f"Simulating SELL at ${fake_price_sell}\n")

result = service.execute_trade('SELL', fake_price_sell)

if result:
    print(f"✅ Order execution returned: {result}")
else:
    print(f"❌ Order execution failed or returned None")

print("\n" + "="*70)
print("SUMMARY")
print("="*70)
print("[✅] If you see orders in the output above, execution works!")
print("[✅] Check your CoinSwitch account for test orders")
print("="*70 + "\n")
