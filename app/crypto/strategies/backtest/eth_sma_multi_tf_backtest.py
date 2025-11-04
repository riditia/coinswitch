# backtest_multi_timeframe.py

import yfinance as yf
import pandas as pd
from backtesting import Backtest, Strategy
from ta.trend import ADXIndicator


def get_data(symbol='BTC-USD', period='1y', interval='30m'):
    """Download historical data"""
    data = yf.download(symbol, period=period, interval=interval, progress=False)
    
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)
    
    column_mapping = {
        'open': 'Open', 'high': 'High', 'low': 'Low', 
        'close': 'Close', 'volume': 'Volume'
    }
    data.columns = [column_mapping.get(col.lower(), col) for col in data.columns]
    
    required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
    data = data[[col for col in required_cols if col in data.columns]]
    data = data.dropna()
    
    return data


class SMACrossoverADXStrategy(Strategy):
    sma_length = 26  
    adx_length = 9
    adx_threshold = 20
    position_size = 0.25
    
    def init(self):
        self.sma = self.I(lambda x: pd.Series(x).rolling(self.sma_length).mean(), 
                          self.data.Close)
        
        adx_indicator = ADXIndicator(
            high=pd.Series(self.data.High),
            low=pd.Series(self.data.Low),
            close=pd.Series(self.data.Close),
            window=self.adx_length,
            fillna=True
        )
        
        self.adx = self.I(lambda: adx_indicator.adx())
        
        self.long_signal_candle = False
        self.short_signal_candle = False
        self.prev_candle_low = None
        self.prev_candle_high = None
    
    def next(self):
        price = self.data.Close[-1]
        prev_price = self.data.Close[-2] if len(self.data.Close) > 1 else price
        
        sma_current = self.sma[-1]
        sma_prev = self.sma[-2] if len(self.sma) > 1 else sma_current
        
        adx_current = self.adx[-1]
        
        if pd.isna(sma_current) or pd.isna(adx_current):
            return
        
        adx_is_trending = adx_current >= self.adx_threshold
        adx_falling_below = adx_current < self.adx_threshold
        
        if self.position and adx_falling_below:
            self.position.close()
            self.long_signal_candle = False
            self.short_signal_candle = False
            return
        
        # LONG SIGNAL
        if (price > sma_current and prev_price <= sma_prev and 
            adx_is_trending and not self.position):
            self.long_signal_candle = True
            self.prev_candle_low = self.data.Low[-1]
            self.short_signal_candle = False
        
        # LONG ENTRY
        if (self.long_signal_candle and price > self.prev_candle_low and 
            price > sma_current and adx_is_trending):
            if self.position.is_short:
                self.position.close()
            self.buy(size=self.position_size)
            self.long_signal_candle = False
        
        # SHORT SIGNAL
        if (price < sma_current and prev_price >= sma_prev and 
            adx_is_trending and not self.position):
            self.short_signal_candle = True
            self.prev_candle_high = self.data.High[-1]
            self.long_signal_candle = False
        
        # SHORT ENTRY
        if (self.short_signal_candle and price < self.prev_candle_high and 
            price < sma_current and adx_is_trending):
            if self.position.is_long:
                self.position.close()
            self.sell(size=self.position_size)
            self.short_signal_candle = False


def optimize_timeframe(interval, symbol='ETH-USD'):
    """Optimize strategy for a specific timeframe"""
    print("\n" + "="*70)
    print(f"OPTIMIZING {interval} TIMEFRAME")
    print("="*70)
    
    # Download data for this timeframe
    data = get_data(symbol, period='60d', interval=interval)
    print(f"Data: {len(data)} candles from {data.index[0]} to {data.index[-1]}")
    
    # Initialize backtest
    bt = Backtest(
        data,
        SMACrossoverADXStrategy,
        cash=100000,
        commission=0.00173,
        exclusive_orders=True,
        trade_on_close=True,
        finalize_trades=True
    )
    
    # Optimize parameters
    print(f"\nOptimizing parameters for {interval}...")
    
    optimization = bt.optimize(
        sma_length=[13, 21, 26, 34, 44, 50, 55, 89, 100, 144],
        adx_threshold=[20, 25],
        adx_length=[9, 14, 20],
        maximize='Sharpe Ratio',
        constraint=lambda p: p.sma_length > 0
    )
    
    print("\n" + "="*70)
    print(f"BEST PARAMETERS FOR {interval}")
    print("="*70)
    print(f"SMA Length: {optimization._strategy.sma_length}")
    print(f"ADX Threshold: {optimization._strategy.adx_threshold}")
    print(f"ADX Length: {optimization._strategy.adx_length}")
    print(f"Sharpe Ratio: {optimization['Sharpe Ratio']:.2f}")
    print(f"Total Return: {optimization['Return [%]']:.2f}%")
    print(f"Max Drawdown: {optimization['Max. Drawdown [%]']:.2f}%")
    print(f"Win Rate: {optimization['Win Rate [%]']:.2f}%")
    print(f"Total Trades: {optimization['# Trades']}")
    print("="*70)
    
    return {
        'interval': interval,
        'sma_length': optimization._strategy.sma_length,
        'adx_threshold': optimization._strategy.adx_threshold,
        'adx_length': optimization._strategy.adx_length,
        'sharpe_ratio': optimization['Sharpe Ratio'],
        'return_pct': optimization['Return [%]'],
        'max_drawdown': optimization['Max. Drawdown [%]'],
        'win_rate': optimization['Win Rate [%]'],
        'num_trades': optimization['# Trades']
    }


if __name__ == '__main__':
    # Test multiple timeframes
    timeframes = ['30m', '1h', '90m', '4h', '1d']
    results = []
    
    for interval in timeframes:
        try:
            result = optimize_timeframe(interval)
            results.append(result)
        except Exception as e:
            print(f"\n[ERROR] Failed to optimize {interval}: {e}")
    
    # Summary comparison
    print("\n" + "="*70)
    print("MULTI-TIMEFRAME COMPARISON")
    print("="*70)
    print(f"{'Interval':<10} {'SMA':<5} {'ADX':<5} {'Sharpe':<8} {'Return%':<10} {'Trades':<8}")
    print("-"*70)
    
    for r in results:
        print(f"{r['interval']:<10} {r['sma_length']:<5} {r['adx_threshold']:<5} "
              f"{r['sharpe_ratio']:<8.2f} {r['return_pct']:<10.2f} {r['num_trades']:<8}")
    
    # Find best timeframe
    best = max(results, key=lambda x: x['sharpe_ratio'])
    print("\n" + "="*70)
    print(f"BEST TIMEFRAME: {best['interval']}")
    print(f"Parameters: SMA={best['sma_length']}, ADX={best['adx_threshold']}, ADX_Length={best['adx_length']}")
    print(f"Sharpe Ratio: {best['sharpe_ratio']:.2f}")
    print("="*70)
