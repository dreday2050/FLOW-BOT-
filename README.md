# FLOW-BOT: Simple Order Flow Momentum Trader

A lean Python bot for minute-by-minute high-vol momentum trades. Proxies order flow from Polygon bars (free tier OK). Backtests TSLA Oct 2024: 51.6% win rate on 279 signals, 0.01% avg 5-min hold.

## Features
- Scans for vol spikes (ATR >1.5x avg) + volume surge + EMA break + flow bias (>0.3 buy pressure).
- Backtest: Historical P&L sim (5-min holds).
- Live: Console alerts with entry/stop/target (2% RR).
- Novel: Tick-rule flow (green candles = buy vol).

## Setup
1. Clone repo: `git clone https://github.com/dreday2050/FLOW-BOT-.git`
2. Install deps: `cd FLOW-BOT-` > `python -m venv venv` > `source venv/bin/activate` (Mac) > `pip install requests pandas numpy`
3. API Key: Free Polygon (polygon.io/dashboard/api-keys) > Edit `flowbot.py` line 7: `API_KEY = 'your_key'`
4. Run backtest: `python flowbot.py`
5. Live scan: Edit bottom to uncomment `run_real_time(SYMBOL)`

## Example Backtest Output

## Trade Logic
- **Long Trigger:** Vol spike + surge + close > EMA + flow >0.3.
- **Exit:** 5-min time stop OR 2% stop-loss OR 2% take-profit (2:1 RR).
- Risk: 1% account per trade.

## Roadmap
- Multi-symbol (NVDA, AMD).
- Alpaca paper trading.
- Rolling flow per minute.

Built by Andrei – First quant project, Oct 2025. Questions? Open issue.

![FlowBot Alert Example](https://via.placeholder.com/600x200?text=🚨+LONG+TSLA+%40+249.50)  <!-- Add screenshot later -->