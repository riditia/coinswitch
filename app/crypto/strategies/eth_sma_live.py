# app/crypto/services/live_trading_service.py

import pandas as pd
import numpy as np
import logging
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import yfinance as yf
from ta.trend import ADXIndicator

from app.crypto.brokers.coinswitch import CryptoBroker
from app.crypto.models import CryptoOrderLog
from app.extensions import db
from app.shared.telegram_service import send_telegram_message

logger = logging.getLogger(__name__)
module = "crypto_live"


class LiveTradingService:
    """
    Live Trading Service for SMA Crossover ADX Strategy
    Runs continuously and executes trades based on signals
    """
    
    def __init__(self, symbol='ETH/USDT', interval='1h', capital_pct=0.25, 
                 sma_length=26, adx_threshold=20, adx_length=9):
        """
        Initialize live trading service.
        
        Args:
            symbol: Trading symbol
            interval: Candle interval ('1h', '30m', '15m', '5m')
            capital_pct: Position size (20-25% of equity)
            sma_length: SMA length (26 for Case 1)
            adx_threshold: ADX threshold (20 for Case 1)
            adx_length: ADX length (9)
        """
        self.symbol = symbol
        self.interval = interval
        self.capital_pct = capital_pct
        self.sma_length = sma_length
        self.adx_threshold = adx_threshold
        self.adx_length = adx_length
        self.exchange = 'c2c2'
        self.broker = CryptoBroker()
        
        # State tracking
        self.is_running = False
        self.long_signal_candle = False
        self.short_signal_candle = False
        self.prev_candle_low = None
        self.prev_candle_high = None
        self.current_position = None  # 'LONG', 'SHORT', or None
        self.entry_price = None
        self.entry_time = None
        self.last_signal_time = None
        self.last_trade_time = None
        
        # Statistics
        self.trades_executed = 0
        self.signals_detected = 0
        self.start_time = datetime.now()
        self.uptime = timedelta()


    def get_ohlcv_data(self, lookback_periods=100):
        """
        Fetch OHLCV data directly from CoinSwitch broker API.
        Uses EXCHANGE_2 (c2c2/Bybit) which is the futures exchange.
        """
        try:
            logger.info(f"[FETCH] Getting {self.symbol} from CoinSwitch API...")
            
            # Calculate time range
            server_time_resp = self.broker.get_server_time()
            if not server_time_resp or 'response' not in server_time_resp:
                logger.error("[ERROR] Could not get server time")
                return None
            
            end_time = server_time_resp['response'].get('serverTime')
            
            # For 1h candles, get 100 candles = 100 hours = ~4 days
            interval_minutes = 60  # 1h
            start_time = end_time - (lookback_periods * interval_minutes * 60 * 1000)
            
            logger.info(f"[TIME] Start: {start_time}, End: {end_time}")
            logger.info(f"[SYMBOL] {self.symbol}, Exchange: EXCHANGE_2")
            
            # Call CoinSwitch klines API (correct method name!)
            response = self.broker.get_klines(
                symbol=self.symbol,           # e.g., 'ETH/USDT'
                interval=interval_minutes,    # 60 for 1h
                start_time=start_time,
                end_time=end_time,
                limit=1000,                   # Max 1000 per API
                exchange='EXCHANGE_2'         # Futures exchange (c2c2)
            )
            
            # Check response status
            if not response or response.get('status_code') != 200:
                logger.error(f"[ERROR] API returned status {response.get('status_code')}: {response}")
                return None
            
            candles = response.get('response')
            if not candles or len(candles) == 0:
                logger.warning(f"[WARN] No candles returned for {self.symbol}")
                return None
            
            logger.info(f"[OK] Got {len(candles)} candles from API")
            
            # Convert to DataFrame
            data = pd.DataFrame(candles)
            
            # Rename columns - CoinSwitch uses: o, h, l, c, v
            column_mapping = {
                'o': 'Open',
                'h': 'High',
                'l': 'Low',
                'c': 'Close',
                'v': 'Volume'
            }
            
            # Rename only columns that exist
            data = data.rename(columns={k: v for k, v in column_mapping.items() if k in data.columns})
            
            # Keep only required columns
            required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
            available_cols = [col for col in required_cols if col in data.columns]
            data = data[available_cols]
            
            if len(available_cols) < 4:
                logger.error(f"[ERROR] Missing OHLC columns. Found: {available_cols}")
                logger.error(f"[DEBUG] DataFrame columns: {data.columns.tolist()}")
                logger.error(f"[DEBUG] First row: {data.iloc[0].to_dict() if len(data) > 0 else 'No data'}")
                return None
            
            # Convert to numeric
            for col in available_cols:
                data[col] = pd.to_numeric(data[col], errors='coerce')
            
            # Remove NaN values
            data = data.dropna()
            
            if len(data) == 0:
                logger.error("[ERROR] No valid data after conversion")
                return None
            
            # Get last lookback_periods candles
            data = data.tail(lookback_periods)
            
            logger.info(f"[OK] Fetched {len(data)} valid candles")
            logger.info(f"[OK] Price range: ${data['Close'].min():.2f} - ${data['Close'].max():.2f}")
            
            return data
        
        except Exception as e:
            logger.error(f"[ERROR] Failed to fetch candles: {e}")
            import traceback
            traceback.print_exc()
            return None
        

    def calculate_indicators(self, data):
        """
        Calculate SMA and ADX indicators.
        
        Args:
            data (pd.DataFrame): OHLCV data
        
        Returns:
            dict: Indicator values
        """
        try:
            # Calculate SMA
            sma = data['Close'].rolling(window=self.sma_length).mean()
            
            # Calculate ADX
            adx_indicator = ADXIndicator(
                high=data['High'],
                low=data['Low'],
                close=data['Close'],
                window=self.adx_length,
                fillna=True
            )
            adx = adx_indicator.adx()
            
            return {
                'sma': sma.iloc[-1],
                'sma_prev': sma.iloc[-2] if len(sma) > 1 else sma.iloc[-1],
                'adx': adx.iloc[-1],
                'adx_prev': adx.iloc[-2] if len(adx) > 1 else adx.iloc[-1],
                'high': data['High'].iloc[-1],
                'low': data['Low'].iloc[-1],
                'close': data['Close'].iloc[-1],
                'prev_close': data['Close'].iloc[-2] if len(data) > 1 else data['Close'].iloc[-1],
                'open': data['Open'].iloc[-1],
                'prev_high': data['High'].iloc[-2] if len(data) > 1 else data['High'].iloc[-1],
                'prev_low': data['Low'].iloc[-2] if len(data) > 1 else data['Low'].iloc[-1]
            }
        
        except Exception as e:
            logger.error(f"Error calculating indicators: {e}")
            return None
    
    def detect_signals(self, indicators):
        """
        Detect buy/sell signals based on indicators.
        
        Args:
            indicators (dict): Indicator values
        
        Returns:
            str: 'BUY', 'SELL', 'CLOSE', or 'HOLD'
        """
        if not indicators:
            return 'HOLD'
        
        close = indicators['close']
        prev_close = indicators['prev_close']
        high = indicators['high']
        low = indicators['low']
        prev_high = indicators['prev_high']
        prev_low = indicators['prev_low']
        
        sma = indicators['sma']
        sma_prev = indicators['sma_prev']
        adx = indicators['adx']
        adx_prev = indicators['adx_prev']
        
        # ADX conditions
        adx_is_trending = adx >= self.adx_threshold
        adx_falling_below = adx < self.adx_threshold
        
        # Exit on weak trend
        if self.current_position and adx_falling_below:
            logger.warning(f"[SIGNAL] ADX fell below {self.adx_threshold}: {adx:.2f}")
            return 'CLOSE'
        
        # LONG SIGNAL DETECTION
        if (close > sma and prev_close <= sma_prev and adx_is_trending and not self.current_position):
            self.long_signal_candle = True
            self.prev_candle_low = low
            self.short_signal_candle = False
            self.last_signal_time = datetime.now()
            self.signals_detected += 1
            logger.info(f"[SIGNAL] LONG signal detected")
            logger.info(f"  Close: {close:.2f}, SMA: {sma:.2f}")
            logger.info(f"  ADX: {adx:.2f} (threshold: {self.adx_threshold})")
            return 'HOLD'  # Wait for confirmation
        
        # LONG ENTRY
        if (self.long_signal_candle and close > self.prev_candle_low and 
            close > sma and adx_is_trending):
            logger.info(f"[SIGNAL] LONG entry confirmed")
            self.long_signal_candle = False
            return 'BUY'
        
        # SHORT SIGNAL DETECTION
        if (close < sma and prev_close >= sma_prev and adx_is_trending and not self.current_position):
            self.short_signal_candle = True
            self.prev_candle_high = high
            self.long_signal_candle = False
            self.last_signal_time = datetime.now()
            self.signals_detected += 1
            logger.info(f"[SIGNAL] SHORT signal detected")
            logger.info(f"  Close: {close:.2f}, SMA: {sma:.2f}")
            logger.info(f"  ADX: {adx:.2f} (threshold: {self.adx_threshold})")
            return 'HOLD'  # Wait for confirmation
        
        # SHORT ENTRY
        if (self.short_signal_candle and close < self.prev_candle_high and 
            close < sma and adx_is_trending):
            logger.info(f"[SIGNAL] SHORT entry confirmed")
            self.short_signal_candle = False
            return 'SELL'
        
        return 'HOLD'
    
    def execute_trade(self, signal, current_price):
        """Execute trade signal - FIXED VERSION."""
        if signal == 'HOLD':
            return False
        
        try:
            # ✅ FIXED: Use correct method name
            balance_info = self.broker.get_wallet_balance()
            
            if balance_info.get('status_code') != 200:
                logger.error(f"[ERROR] Failed to fetch balance: {balance_info}")
                return False
            
            # Extract balance from response
            response_data = balance_info.get('response', {})
            available_balance = self._extract_balance(response_data)
            
            if not available_balance or available_balance <= 0:
                logger.error(f"[ERROR] Invalid balance: {available_balance}")
                return False
            
            position_size = (available_balance * self.capital_pct) / current_price
            
            logger.info(f"[TRADE] Signal: {signal}, Position Size: {position_size:.6f}, Price: ${current_price:.2f}")
            
            if signal == 'BUY':
                result = self.broker.place_order(
                    symbol=self.symbol,
                    side='BUY',
                    order_type='MARKET',
                    quantity=position_size,
                    exchange='EXCHANGE_2'
                )
                
                if result and result.get('status_code') == 200:
                    self.current_position = 'LONG'
                    self.entry_price = current_price
                    self.entry_time = datetime.now()
                    self.last_trade_time = datetime.now()
                    self.trades_executed += 1
                    
                    msg = f"BUY Signal - {self.symbol}\nQty: {position_size:.6f}\nPrice: ${current_price:.2f}"
                    send_telegram_message(module, msg)
                    return True
                else:
                    logger.error(f"[ERROR] BUY order failed: {result}")
                    return False
            
            elif signal == 'SELL':
                result = self.broker.place_order(
                    symbol=self.symbol,
                    side='SELL',
                    order_type='MARKET',
                    quantity=position_size,
                    exchange='EXCHANGE_2'
                )
                
                if result and result.get('status_code') == 200:
                    self.current_position = 'SHORT'
                    self.entry_price = current_price
                    self.entry_time = datetime.now()
                    self.last_trade_time = datetime.now()
                    self.trades_executed += 1
                    
                    msg = f"SELL Signal - {self.symbol}\nQty: {position_size:.6f}\nPrice: ${current_price:.2f}"
                    send_telegram_message(module, msg)
                    return True
                else:
                    logger.error(f"[ERROR] SELL order failed: {result}")
                    return False
        
        except Exception as e:
            logger.error(f"[ERROR] Exception executing trade: {e}")
            return False
        
        return False

    
    def _extract_balance(self, balance_info):
        """Extract balance from response."""
        try:
            if 'data' in balance_info:
                if 'available' in balance_info['data']:
                    return float(balance_info['data']['available'])
                elif 'balance' in balance_info['data']:
                    return float(balance_info['data']['balance'])
            
            if 'balance' in balance_info:
                return float(balance_info['balance'])
            
            return None
        except:
            return None
    
    def run_loop(self, check_interval=300):
        """
        Main trading loop.
        
        Args:
            check_interval (int): Check for signals every N seconds (default 5 min)
        """
        logger.info("=" * 70)
        logger.info("🚀 STARTING LIVE TRADING SERVICE")
        logger.info("=" * 70)
        logger.info(f"Symbol: {self.symbol}")
        logger.info(f"Interval: {self.interval}")
        logger.info(f"Check Interval: {check_interval}s")
        logger.info(f"SMA Length: {self.sma_length}")
        logger.info(f"ADX Threshold: {self.adx_threshold}")
        logger.info(f"Capital %: {self.capital_pct*100:.0f}%")
        logger.info("=" * 70)
        
        self.is_running = True
        self.start_time = datetime.now()
        error_count = 0
        max_errors = 5
        
        try:
            while self.is_running:
                try:
                    logger.info(f"\n[CHECK] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - Checking for signals...")
                    
                    # Fetch data
                    data = self.get_ohlcv_data(lookback_periods=100)
                    if data is None:
                        logger.warning("Could not fetch data, retrying...")
                        error_count += 1
                        if error_count >= max_errors:
                            logger.error(f"Max errors ({max_errors}) reached, stopping...")
                            break
                        time.sleep(check_interval)
                        continue
                    
                    error_count = 0  # Reset error count
                    
                    # Calculate indicators
                    indicators = self.calculate_indicators(data)
                    if indicators is None:
                        logger.warning("Could not calculate indicators, retrying...")
                        time.sleep(check_interval)
                        continue
                    
                    # Detect signals
                    signal = self.detect_signals(indicators)
                    
                    # Log current status
                    logger.info(f"[STATUS] Price: ${indicators['close']:.2f}, SMA: {indicators['sma']:.2f}, ADX: {indicators['adx']:.2f}")
                    logger.info(f"[STATUS] Position: {self.current_position or 'NONE'}, Signal: {signal}")
                    
                    # Execute trade if signal
                    if signal != 'HOLD':
                        self.execute_trade(signal, indicators['close'])
                    
                    # Sleep before next check
                    logger.info(f"[INFO] Next check in {check_interval}s...")
                    time.sleep(check_interval)
                
                except KeyboardInterrupt:
                    logger.info("[STOP] User pressed Ctrl+C")
                    break
                except Exception as e:
                    logger.error(f"Error in trading loop: {e}")
                    error_count += 1
                    time.sleep(10)
        
        finally:
            self.is_running = False
            self._print_session_summary()
    
    def _print_session_summary(self):
        """Print session summary."""
        uptime = datetime.now() - self.start_time
        hours = int(uptime.total_seconds() // 3600)
        minutes = int((uptime.total_seconds() % 3600) // 60)
        
        logger.info("\n" + "=" * 70)
        logger.info("SESSION SUMMARY")
        logger.info("=" * 70)
        logger.info(f"Uptime: {hours}h {minutes}m")
        logger.info(f"Signals Detected: {self.signals_detected}")
        logger.info(f"Trades Executed: {self.trades_executed}")
        logger.info(f"Current Position: {self.current_position or 'NONE'}")
        if self.entry_price:
            logger.info(f"Entry Price: ${self.entry_price:.2f}")
        logger.info("=" * 70 + "\n")
    
    def stop(self):
        """Stop the trading service."""
        logger.info("[STOP] Stopping trading service...")
        self.is_running = False
