# app/crypto/services/live_trading_service.py (COMPLETE)

import pandas as pd
import numpy as np
import logging
import time
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import yfinance as yf
from ta.trend import ADXIndicator
import traceback

from app.crypto.brokers.coinswitch import CryptoBroker
from app.crypto.models import CryptoOrderLog
from app.extensions import db
from app.shared.telegram_service import send_telegram_message

logger = logging.getLogger(__name__)
module = "crypto_live"


class LiveTradingService:
    """Production-Ready Live Trading Service for SMA Crossover ADX Strategy"""
    
    def __init__(self, symbol='ETH/USDT', interval='1h', capital_pct=0.25, 
                 sma_length=26, adx_threshold=20, adx_length=9,
                 max_retries=3, retry_delay=5):
        """Initialize live trading service with production settings."""
        self.symbol = symbol
        # self.order_symbol = self._convert_symbol_for_orders()
        self.interval = interval
        self.capital_pct = capital_pct
        self.sma_length = sma_length
        self.adx_threshold = adx_threshold
        self.adx_length = adx_length
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        
        # Broker initialization
        self.broker = None
        self._initialize_broker()
        
        # State tracking
        self.is_running = False
        self.long_signal_candle = False
        self.short_signal_candle = False
        self.prev_candle_low = None
        self.prev_candle_high = None
        self.current_position = None
        self.entry_price = None
        self.entry_time = None
        self.last_signal_time = None
        self.last_trade_time = None
        
        # Statistics
        self.trades_executed = 0
        self.signals_detected = 0
        self.successful_checks = 0
        self.failed_checks = 0
        self.start_time = datetime.now()
        
        # Health monitoring
        self.last_api_call_success = datetime.now()
        self.consecutive_api_failures = 0
        self.max_consecutive_failures = 5
        self.broker_is_healthy = True
        
        logger.info(f"[INIT] LiveTradingService initialized for {symbol}")
    
    def _initialize_broker(self):
        """Initialize broker with error handling."""
        try:
            self.broker = CryptoBroker()
            logger.info("[OK] CryptoBroker initialized successfully")
        except Exception as e:
            logger.error(f"[ERROR] Failed to initialize broker: {e}")
            self.broker = None


    def _convert_symbol_for_orders(self):
        """
        Convert symbol format for order placement.
        ETH/USDT → ETHUSD (for futures)
        BTC/USDT → BTCUSD (for futures)
        """
        return self.symbol.replace('/USDT', 'USD').replace('/', '')
    

    def _extract_balance(self, balance_info):
        """
        Extract balance from CoinSwitch API response (handles both formats).
        
        Format 1: With 'data' wrapper
        Format 2: Direct response (no 'data' wrapper)
        """
        try:
            if not isinstance(balance_info, dict):
                logger.warning(f"[WARN] Balance info is not a dict: {type(balance_info)}")
                return None
            
            # Handle both response formats
            if 'data' in balance_info:
                data = balance_info['data']
            else:
                data = balance_info
            
            # Extract balance
            if 'base_asset_balances' in data and isinstance(data['base_asset_balances'], list):
                if len(data['base_asset_balances']) > 0:
                    base_asset = data['base_asset_balances'][0]
                    base_currency = base_asset.get('base_asset', 'USDT')
                    
                    if 'balances' in base_asset:
                        balances = base_asset['balances']
                        
                        # Get available balance
                        available = balances.get('total_available_balance')
                        if available:
                            try:
                                balance_val = float(available)
                                logger.info(f"[OK] Extracted {base_currency} balance: {balance_val}")
                                return balance_val
                            except:
                                pass
            
            logger.warning(f"[WARN] Could not extract balance")
            return None
        
        except Exception as e:
            logger.error(f"[ERROR] Error extracting balance: {e}")
            return None
    

    def get_ohlcv_data(self, lookback_periods=100):
        """
        Fetch OHLCV data from CoinSwitch API (NOT Yahoo Finance).
        
        Uses real broker data from c2c2 (Exchange 2 / Bybit).
        This ensures prices match TradingView and your live trades.
        """
        try:
            logger.info(f"[FETCH] Getting {self.symbol} from CoinSwitch API...")
            
            # Calculate time range (for 1h candles)
            server_time = self.broker.get_server_time()
            end_time = server_time['response']['serverTime']
            start_time = end_time - (lookback_periods * 60 * 60 * 1000)
            
            # Fetch candles from CoinSwitch (real broker data)
            candles = self.broker.get_klines(
                symbol=self.symbol,      # Correct symbol for c2c2
                interval=60,            # 1 hour candles
                start_time=start_time,
                end_time=end_time,
                exchange='EXCHANGE_2'         # C2C2 / Bybit
            )
            
            if not candles or len(candles) == 0:
                logger.warning("[WARN] No candles returned from CoinSwitch API")
                return None
            
            # Convert to DataFrame
            data = pd.DataFrame(candles)
            
            # Map CoinSwitch field names to standard OHLCV names
            # CoinSwitch uses: o, h, l, c, volume
            column_mapping = {
                'o': 'Open',
                'h': 'High',
                'l': 'Low',
                'c': 'Close',
                'volume': 'Volume'
            }
            
            # Rename columns
            data = data.rename(columns=column_mapping)
            
            # Keep only required columns
            required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
            data = data[[col for col in required_cols if col in data.columns]]
            
            # Convert to numeric (CoinSwitch returns strings)
            for col in required_cols:
                if col in data.columns:
                    data[col] = pd.to_numeric(data[col], errors='coerce')
            
            # Remove NaN values
            data = data.dropna()
            
            # Get last lookback_periods candles
            data = data.tail(lookback_periods)
            print("OHLCV Data:" + data)
            logger.info(f"[OK] Fetched {len(data)} candles from CoinSwitch")
            logger.info(f"[OK] Price range: ${data['Close'].min():.2f} - ${data['Close'].max():.2f}")
            
            return data
        
        except Exception as e:
            logger.error(f"[ERROR] Failed to fetch candles: {e}")
            import traceback
            traceback.print_exc()
            return None
   

    def calculate_indicators(self, data):
        """Calculate SMA and ADX indicators with error handling."""
        try:
            if data is None or data.empty or len(data) < self.sma_length:
                logger.warning(f"[WARN] Insufficient data for indicators")
                return None
            
            sma = data['Close'].rolling(window=self.sma_length).mean()
            
            adx_indicator = ADXIndicator(
                high=data['High'],
                low=data['Low'],
                close=data['Close'],
                window=self.adx_length,
                fillna=True
            )
            adx = adx_indicator.adx()
            
            if pd.isna(sma.iloc[-1]) or pd.isna(adx.iloc[-1]):
                logger.warning("[WARN] Calculated indicators contain NaN")
                return None
            
            return {
                'sma': float(sma.iloc[-1]),
                'sma_prev': float(sma.iloc[-2]) if len(sma) > 1 else float(sma.iloc[-1]),
                'adx': float(adx.iloc[-1]),
                'adx_prev': float(adx.iloc[-2]) if len(adx) > 1 else float(adx.iloc[-1]),
                'high': float(data['High'].iloc[-1]),
                'low': float(data['Low'].iloc[-1]),
                'close': float(data['Close'].iloc[-1]),
                'prev_close': float(data['Close'].iloc[-2]) if len(data) > 1 else float(data['Close'].iloc[-1]),
                'open': float(data['Open'].iloc[-1]),
                'prev_high': float(data['High'].iloc[-2]) if len(data) > 1 else float(data['High'].iloc[-1]),
                'prev_low': float(data['Low'].iloc[-2]) if len(data) > 1 else float(data['Low'].iloc[-1])
            }
        
        except Exception as e:
            logger.error(f"[ERROR] Error calculating indicators: {e}")
            return None


    def detect_signals(self, indicators):
        """Detect buy/sell signals with validation."""
        if not indicators:
            return 'HOLD'
        
        try:
            close = indicators['close']
            prev_close = indicators['prev_close']
            high = indicators['high']
            low = indicators['low']
            prev_high = indicators['prev_high']
            prev_low = indicators['prev_low']
            
            sma = indicators['sma']
            sma_prev = indicators['sma_prev']
            adx = indicators['adx']
            
            if not all(isinstance(v, (int, float)) and not pd.isna(v) 
                      for v in [close, sma, adx]):
                logger.warning("[WARN] Invalid indicator values")
                return 'HOLD'
            
            adx_is_trending = adx >= self.adx_threshold
            adx_falling_below = adx < self.adx_threshold
            
            if self.current_position and adx_falling_below:
                logger.warning(f"[SIGNAL] ADX fell below {self.adx_threshold}: {adx:.2f}")
                return 'CLOSE'
            
            if (close > sma and prev_close <= sma_prev and adx_is_trending and 
                not self.current_position):
                
                self.long_signal_candle = True
                self.prev_candle_low = low
                self.short_signal_candle = False
                self.last_signal_time = datetime.now()
                self.signals_detected += 1
                
                logger.info(f"[SIGNAL] LONG signal detected")
                return 'HOLD'
            
            if (self.long_signal_candle and close > self.prev_candle_low and 
                close > sma and adx_is_trending):
                
                logger.info(f"[SIGNAL] LONG entry confirmed at ${close:.2f}")
                self.long_signal_candle = False
                return 'BUY'
            
            if (close < sma and prev_close >= sma_prev and adx_is_trending and 
                not self.current_position):
                
                self.short_signal_candle = True
                self.prev_candle_high = high
                self.long_signal_candle = False
                self.last_signal_time = datetime.now()
                self.signals_detected += 1
                
                logger.info(f"[SIGNAL] SHORT signal detected")
                return 'HOLD'
            
            if (self.short_signal_candle and close < self.prev_candle_high and 
                close < sma and adx_is_trending):
                
                logger.info(f"[SIGNAL] SHORT entry confirmed at ${close:.2f}")
                self.short_signal_candle = False
                return 'SELL'
            
            return 'HOLD'
        
        except Exception as e:
            logger.error(f"[ERROR] Error detecting signals: {e}")
            return 'HOLD'


    def execute_trade(self, signal, current_price):
        """Execute trade signal with full error handling."""
        if signal == 'HOLD' or not self.broker:
            return False
        
        try:
            balance_info = self.broker.get_wallet_balance()
            if 'error' in balance_info or not balance_info:
                logger.error(f"[ERROR] Failed to fetch balance: {balance_info}")
                self.consecutive_api_failures += 1
                return False
            
            available_balance = self._extract_balance(balance_info)
            if not available_balance or available_balance <= 0:
                logger.error(f"[ERROR] Invalid balance: {available_balance}")
                return False
            
            position_size = (available_balance * self.capital_pct) / current_price
            
            if position_size <= 0:
                logger.warning(f"[WARN] Invalid position size: {position_size}")
                return False
            
            logger.info(f"[TRADE] Executing {signal} order")
            logger.info(f"  Available Balance: ${available_balance:.2f}")
            logger.info(f"  Position Size: {position_size:.6f}")
            logger.info(f"  Price: ${current_price:.2f}")
            
            if signal == 'BUY':
                result = self.broker.place_order({
                    'symbol': self.symbol,
                    'transactionType': 'BUY',
                    'quantity': position_size,
                    'orderType': 'MARKET',
                    'leverage': 5
                })
                
                if result and 'error' not in result:
                    self.current_position = 'LONG'
                    self.entry_price = current_price
                    self.entry_time = datetime.now()
                    self.last_trade_time = datetime.now()
                    self.trades_executed += 1
                    self.consecutive_api_failures = 0
                    
                    msg = f"BUY Signal - {self.symbol}\nQty: {position_size:.6f}\nPrice: ${current_price:.2f}"
                    send_telegram_message(module, msg)
                    return True
                else:
                    logger.error(f"[ERROR] BUY order failed: {result}")
                    self.consecutive_api_failures += 1
                    return False
            
            elif signal == 'SELL':
                result = self.broker.place_order({
                    'symbol': self.symbol,
                    'transactionType': 'SELL',
                    'quantity': position_size,
                    'orderType': 'MARKET',
                    'leverage': 1
                })
                
                if result and 'error' not in result:
                    self.current_position = 'SHORT'
                    self.entry_price = current_price
                    self.entry_time = datetime.now()
                    self.last_trade_time = datetime.now()
                    self.trades_executed += 1
                    self.consecutive_api_failures = 0
                    
                    msg = f"SELL Signal - {self.symbol}\nQty: {position_size:.6f}\nPrice: ${current_price:.2f}"
                    send_telegram_message(module, msg)
                    return True
                else:
                    logger.error(f"[ERROR] SELL order failed: {result}")
                    self.consecutive_api_failures += 1
                    return False
        
        except Exception as e:
            logger.error(f"[ERROR] Exception executing trade: {e}")
            self.consecutive_api_failures += 1
            return False
        
        return False


    def run_loop(self, check_interval=300):
        """Main trading loop with comprehensive error handling."""
        logger.info("="*70)
        logger.info("[START] STARTING LIVE TRADING SERVICE")
        logger.info("="*70)
        logger.info(f"Symbol: {self.symbol}")
        logger.info(f"SMA: {self.sma_length}, ADX: {self.adx_threshold}")
        logger.info("="*70)
        
        self.is_running = True
        self.start_time = datetime.now()
        
        try:
            while self.is_running:
                try:
                    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    logger.info(f"\n[CHECK] {now_str} - Checking for signals...")
                    
                    data = self.get_ohlcv_data(lookback_periods=100)
                    if data is None:
                        self.failed_checks += 1
                        logger.warning("[WARN] Failed to fetch data")
                        time.sleep(check_interval)
                        continue
                    
                    indicators = self.calculate_indicators(data)
                    if indicators is None:
                        self.failed_checks += 1
                        logger.warning("[WARN] Failed to calculate indicators")
                        time.sleep(check_interval)
                        continue
                    
                    self.successful_checks += 1
                    signal = self.detect_signals(indicators)
                    
                    logger.info(f"[STATUS] Price: ${indicators['close']:.2f}")
                    logger.info(f"[STATUS] SMA: {indicators['sma']:.2f}")
                    logger.info(f"[STATUS] ADX: {indicators['adx']:.2f}")
                    logger.info(f"[STATUS] Signal: {signal}")
                    
                    if signal != 'HOLD':
                        self.execute_trade(signal, indicators['close'])
                    
                    logger.info(f"[INFO] Next check in {check_interval}s...")
                    time.sleep(check_interval)
                
                except KeyboardInterrupt:
                    logger.info("[STOP] User pressed Ctrl+C")
                    break
                except Exception as e:
                    logger.error(f"[ERROR] Cycle error: {e}")
                    self.consecutive_api_failures += 1
                    time.sleep(10)
        
        finally:
            self.is_running = False


    def stop(self):
        """Stop the trading service gracefully."""
        logger.info("[STOP] Stopping trading service...")
        self.is_running = False

