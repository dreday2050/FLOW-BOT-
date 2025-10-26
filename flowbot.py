import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time

# Config
API_KEY = 'kMpzKMnm3p0okvTlNV871GYxVt3T8Nc0'
BASE_URL = 'https://api.polygon.io'
SYMBOL = 'TSLA'

def fetch_minute_bars(symbol, start_date, end_date):
    """Fetch 1-min OHLCV bars from Polygon."""
    url = f"{BASE_URL}/v2/aggs/ticker/{symbol}/range/1/minute/{start_date}/{end_date}"
    params = {'apiKey': API_KEY, 'adjusted': 'true', 'sort': 'asc', 'limit': 50000}
    response = requests.get(url, params=params)
    data = response.json()
    if 'results' in data and data['results']:
        df = pd.DataFrame(data['results'])
        df['timestamp'] = pd.to_datetime(df['t'], unit='ms')
        df = df.set_index('timestamp')
        df = df[['o', 'h', 'l', 'c', 'v']]
        df.columns = ['open', 'high', 'low', 'close', 'volume']
        return df
    print("No data fetched—check API key/dates.")
    return pd.DataFrame()

def get_nbbos(df_bars):
    """Proxy bid/ask from bars (midpoint rough)."""
    df_bars['mid'] = (df_bars['high'] + df_bars['low']) / 2
    df_bars['bid_proxy'] = df_bars['close'] * 0.999
    df_bars['ask_proxy'] = df_bars['close'] * 1.001
    return df_bars

def compute_indicators(df):
    """Vol, momentum basics."""
    df['tr'] = np.maximum(df['high'] - df['low'],
                          np.maximum(abs(df['high'] - df['close'].shift()),
                                     abs(df['low'] - df['close'].shift())))
    df['atr_5'] = df['tr'].rolling(5).mean()
    df['atr_20'] = df['tr'].rolling(20).mean()
    df['vol_spike'] = df['atr_5'] > (1.5 * df['atr_20'])
    df['ema_5'] = df['close'].ewm(span=5).mean()
    df['momentum'] = np.where(df['close'] > df['ema_5'], 1, -1)
    df['vol_avg'] = df['volume'].rolling(20).mean()
    df['vol_surge'] = df['volume'] > (1.5 * df['vol_avg'])
    df['returns'] = df['close'].pct_change()
    return df

def compute_flow_score(df):
    """Bar proxy: Tick rule (close > open = buy vol). Last 10 mins rolling."""
    if len(df) < 10:
        return 0.0
    recent = df.tail(10).copy()  # Last 10 mins
    recent['buy_vol'] = np.where(recent['close'] > recent['open'], recent['volume'], 0)
    recent['sell_vol'] = np.where(recent['close'] < recent['open'], recent['volume'], 0)
    buy_total = recent['buy_vol'].sum()
    sell_total = recent['sell_vol'].sum()
    total_vol = buy_total + sell_total
    if total_vol == 0:
        return 0.0
    return (buy_total - sell_total) / total_vol  # -1 to 1 buy bias

def compute_signals(df, flow_score):
    """High-vol momentum + flow filter."""
    df = compute_indicators(df)
    df['flow_score'] = flow_score
    df['signal'] = np.where(
        (df['vol_spike']) & (df['vol_surge']) & (df['momentum'] == 1) & (flow_score > 0.3),
        1,  # Long
        np.where(
            (df['vol_spike']) & (df['vol_surge']) & (df['momentum'] == -1) & (flow_score < -0.3),
            -1, 0  # Short or hold
        )
    )
    # Quick backtest proxy (5-min hold)
    df['future_ret'] = df['close'].shift(-5) / df['close'] - 1
    df['pnl'] = df['signal'] * df['future_ret']
    if len(df) > 0:
        win_rate = (df['pnl'] > 0).sum() / (df['signal'] != 0).sum() * 100 if (df['signal'] != 0).sum() > 0 else 0
        avg_pnl = df['pnl'][df['signal'] != 0].mean() * 100 if (df['signal'] != 0).sum() > 0 else 0
        print(f"Backtest: Win Rate {win_rate:.1f}% | Avg Trade {avg_pnl:.2f}% (on {(df['signal'] != 0).sum()} signals)")
    return df

def run_backtest(symbol='TSLA'):
    """Historical test."""
    start = '2024-10-01'
    end = '2024-10-25'
    print(f"Fetching {symbol} bars {start} to {end}...")
    df = fetch_minute_bars(symbol, start, end)
    if df.empty:
        return
    df = get_nbbos(df)
    flow_score = compute_flow_score(df)
    df = compute_signals(df, flow_score)
    # Print all trades (signals only)
    trades_df = df[df['signal'] != 0].copy()
    trades_df['direction'] = np.where(trades_df['signal'] == 1, 'LONG', 'SHORT')
    trades_df['pnl_pct'] = trades_df['pnl'] * 100
    if not trades_df.empty:
        print("\n=== ALL TRADES ===")
        for _, trade in trades_df.iterrows():
            print(f"{trade.name.strftime('%Y-%m-%d %H:%M')} | {trade['direction']} | Entry: ${trade['close']:.2f} | 5-min P&L: {trade['pnl_pct']:.2f}%")
        print(f"Total Trades: {len(trades_df)} | Winners: {(trades_df['pnl'] > 0).sum()}")
    else:
        print("No trades triggered.")
    print(df[['close', 'vol_spike', 'signal', 'flow_score']].tail(10))
    print(f"High-vol minutes: {df['vol_spike'].sum()} / {len(df)}")

if __name__ == "__main__":
    print("FlowBot Ready. Run backtest or live?")
    run_backtest(SYMBOL)