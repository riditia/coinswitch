# app/crypto/services/data_provider.py
# Service to fetch historical OHLCV data for cryptocurrencies

import yfinance as yf
import pandas as pd

def get_ohlcv_data(symbol, interval='30m', period='59d'):
    """
    Fetches historical OHLCV data for a given symbol.

    :param symbol: Ticker symbol (e.g., 'BTC-USD').
    :param interval: Data interval (e.g., '1m', '5m', '15m', '30m', '60m', '90m', '1h', '1d', '5d', '1wk', '1mo', '3mo').
    :param period: Data period (e.g., '1d', '5d', '1mo', '3mo', '6mo', '1y', '2y', '5y', '10y', 'ytd', 'max').
    :return: Pandas DataFrame with OHLCV data.
    """
    try:
        ticker = yf.Ticker(symbol)
        data = ticker.history(period=period, interval=interval)
        if data.empty:
            print(f"No data found for symbol {symbol} with interval {interval} and period {period}.")
            return None
        return data
    except Exception as e:
        print(f"Error fetching data for {symbol}: {e}")
        return None
