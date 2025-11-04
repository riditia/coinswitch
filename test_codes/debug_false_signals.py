# debug_data_source.py

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import yfinance as yf
import pandas as pd
from ta.trend import ADXIndicator
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

print("\n" + "="*70)
print("DATA SOURCE COMPARISON: Yahoo Finance vs TradingView")
print("="*70 + "\n")

# Symbol and parameters
symbol = 'ETH-USD'
interval = '1h'
sma_length = 26
adx_length = 9

# Fetch from Yahoo Finance
print(f"[FETCH] Getting {symbol} from Yahoo Finance ({interval} interval)...")
yf_data = yf.download(
    symbol,
    interval=interval,
    period='180d',
    progress=False
)

if isinstance(yf_data.columns, pd.MultiIndex):
    yf_data.columns = yf_data.columns.get_level_values(0)

column_mapping = {
    'open': 'Open', 'high': 'High', 'low': 'Low', 
    'close': 'Close', 'volume': 'Volume'
}
yf_data.columns = [column_mapping.get(col.lower(), col) for col in yf_data.columns]

required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
yf_data = yf_data[[col for col in required_cols if col in yf_data.columns]]
yf_data = yf_data.dropna()
yf_data = yf_data.tail(100)

print(f"[OK] Yahoo Finance data: {len(yf_data)} candles")
print(f"[OK] Date range: {yf_data.index[0]} to {yf_data.index[-1]}\n")

# Show last 5 candles from Yahoo Finance
print("YAHOO FINANCE - Last 5 Candles:")
print("─" * 70)
print(f"{'DateTime':<25} {'Open':<12} {'High':<12} {'Low':<12} {'Close':<12}")
print("─" * 70)
for idx, row in yf_data.tail(5).iterrows():
    print(f"{str(idx):<25} {row['Open']:<12.2f} {row['High']:<12.2f} {row['Low']:<12.2f} {row['Close']:<12.2f}")

# Calculate indicators from Yahoo Finance
print("\n" + "="*70)
print("INDICATORS - Yahoo Finance Data")
print("="*70 + "\n")

sma_yf = yf_data['Close'].rolling(window=sma_length).mean()

adx_indicator = ADXIndicator(
    high=yf_data['High'],
    low=yf_data['Low'],
    close=yf_data['Close'],
    window=adx_length,
    fillna=True
)
adx_yf = adx_indicator.adx()

print(f"Last Candle (Yahoo Finance):")
print(f"  Time: {yf_data.index[-1]}")
print(f"  Close: ${yf_data['Close'].iloc[-1]:.2f}")
print(f"  SMA(26): ${sma_yf.iloc[-1]:.2f}")
print(f"  ADX(9): {adx_yf.iloc[-1]:.2f}")
print(f"  Previous Close: ${yf_data['Close'].iloc[-2]:.2f}")
print(f"  Previous SMA: ${sma_yf.iloc[-2]:.2f}")

print(f"\nLast 5 SMA values:")
for i, (idx, sma_val) in enumerate(sma_yf.tail(5).items(), 1):
    close_val = yf_data['Close'].iloc[-6+i]
    print(f"  {i}: Close=${close_val:.2f}, SMA=${sma_val:.2f}, Diff=${close_val-sma_val:+.2f}")

print(f"\nLast 5 ADX values:")
for i, (idx, adx_val) in enumerate(adx_yf.tail(5).items(), 1):
    print(f"  {i}: ADX={adx_val:.2f}")

# Check for crossover
print("\n" + "="*70)
print("SIGNAL DETECTION")
print("="*70 + "\n")

close = yf_data['Close'].iloc[-1]
prev_close = yf_data['Close'].iloc[-2]
sma = sma_yf.iloc[-1]
sma_prev = sma_yf.iloc[-2]
adx = adx_yf.iloc[-1]
adx_threshold = 20

print(f"Current Candle:")
print(f"  Close: ${close:.2f}")
print(f"  SMA: ${sma:.2f}")
print(f"  Relationship: Close {'>' if close > sma else '<'} SMA")
print(f"  ADX: {adx:.2f} (threshold: {adx_threshold})")

print(f"\nPrevious Candle:")
print(f"  Close: ${prev_close:.2f}")
print(f"  SMA: ${sma_prev:.2f}")
print(f"  Relationship: Close {'>' if prev_close > sma_prev else '<'} SMA")

print(f"\nCrosover Check:")
print(f"  prev_close <= sma_prev: {prev_close} <= {sma_prev:.2f} = {prev_close <= sma_prev}")
print(f"  close > sma: {close} > {sma:.2f} = {close > sma}")
print(f"  adx >= {adx_threshold}: {adx:.2f} >= {adx_threshold} = {adx >= adx_threshold}")

is_long_signal = (close > sma and prev_close <= sma_prev and adx >= adx_threshold)
is_short_signal = (close < sma and prev_close >= sma_prev and adx >= adx_threshold)

print(f"\n📊 SIGNAL RESULT:")
print(f"  Long Signal: {is_long_signal}")
print(f"  Short Signal: {is_short_signal}")

print("\n" + "="*70)
print("ACTION ITEMS:")
print("="*70)
print("1. Compare these values with TradingView chart for same time period")
print("2. Check if timeframe matches (1h on TradingView)")
print("3. Check if you're looking at same symbol (ETH-USD)")
print("4. Note any price differences between Yahoo Finance and TradingView")
print("="*70 + "\n")
