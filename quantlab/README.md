# quantlab - 15 quant strategies, a backtester and a paper-trading account

Pure Python (numpy, pandas, scipy, statsmodels, matplotlib). See `STRATEGIES.md` for the list and concepts.

## Setup
```bash
pip install -r requirements.txt
pip install yfinance      # optional but recommended for live data
```
Data comes from yfinance -> Yahoo HTTPS -> Stooq, in that order, cached for 12h in `.quantlab_cache/`.
If none work it falls back to a **synthetic** market with a loud warning (test data only).
Use `--source synthetic` to force it, or `--source csv:prices.csv` for your own adjusted closes
(columns = tickers, first column = date).

## Backtest
```bash
python -m quantlab list
python -m quantlab backtest tsmom --start 2010-01-01 --plot tsmom.png
python -m quantlab backtest pairs -p entry_z=1.5 -p n_pairs=10 --cost-bps 10
python -m quantlab compare --report report.html          # all 15 + SPY, HTML report
python -m quantlab compare --strategies tsmom,riskparity,dualmom --start 2015-01-01
```
Convention: signal at close t, trade at close t, earn day t+1 (no look-ahead; `tests/check_causality.py` proves
each strategy's weights at t do not change when future data is removed).

## Paper trading ("mimic the trade with current market data")
```bash
python -m quantlab paper-init mybook xsmom --capital 100000
python -m quantlab paper-replay mybook --days 60   # fast-forward: trade the last 60 real days bar by bar
python -m quantlab paper-run mybook                # run each trading day after the close (fetch, mark, rebalance)
python -m quantlab paper-status mybook
python -m quantlab paper-list
```
Accounts live in `paper_accounts/<name>.json`: cash, positions, every fill (with slippage + fees) and daily equity.
Run `paper-run` daily (cron / Task Scheduler) to forward-test with live prices. Set `QUANTLAB_ACCOUNTS` to move the folder.
Option strategies (`shortvol`, `coveredcall`) are tracked as model return streams, not as option positions.

## Tests
```bash
python tests/check_causality.py   # no look-ahead
python tests/check_sanity.py      # option pricing fair-value, benchmark, pairs detection
```

## Not financial advice
Educational research code. Backtests overstate live performance. Paper trade first.
