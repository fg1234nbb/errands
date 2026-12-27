# altlab - models for the strategies that need non-price data

Separate from `quantlab` (no shared code, no imports). Nine models, each reads CSV files **you** supply:

| key | model | needs (see DATA_REQUEST.md) |
|---|---|---|
| `warrant_hedge` | Thorp-Kassouf warrant hedging | stock prices, warrant prices, warrant terms |
| `convert_arb` | Convertible-bond arbitrage | stock prices, bond prices, bond terms |
| `merger_arb` | Merger / risk arbitrage | stock prices, deal list (incl. failed deals) |
| `etf_arb` | ETF premium/discount (index) arbitrage | ETF close + NAV |
| `futures_basis` | Index futures cash-and-carry | futures settlements, spot, rate, dividend yield |
| `swap_spread` | Swap-spread / LTCM-style convergence | swap rates + Treasury yields |
| `market_making` | Avellaneda-Stoikov market making | L1 quotes + trade prints (tick data) |
| `fx_carry` | FX carry | spot FX, short rates |
| `value_quality` | Value + quality equity factor | prices, point-in-time fundamentals |

**Start with `DATA_REQUEST.md`** - it lists every file, column, unit, history length and typical source, in a suggested order of difficulty.

## Workflow
```bash
pip install -r requirements.txt
python -m altlab list
python -m altlab demo-data all --out demo          # synthetic data in the right format (test only)
python -m altlab backtest fx_carry --data demo/fx_carry --out results/

# with your own data:
python -m altlab template merger_arb --out data/merger_arb      # empty files with headers + example rows
#   ... fill in the CSVs ...
python -m altlab validate merger_arb --data data/merger_arb     # tells you exactly what is wrong
python -m altlab backtest merger_arb --data data/merger_arb -p min_ann_spread=0.06 --out results/
python -m altlab data-request --out DATA_REQUEST.md             # regenerate the data spec
```
`backtest --out` writes returns CSV, trade log CSV and an equity chart. Every parameter is overridable with `-p name=value`
(defaults are listed per model in DATA_REQUEST.md).

## Tests
`python tests/check_models.py` - 16 economic checks (hedge neutrality, convertible pricing limits, merger spread capture,
basis arbitrage profit and costs, no look-ahead in fundamentals/FX, market-making inventory limits...).

## Read this before trusting any number
* The demo data is synthetic with planted effects. It proves the code works, not that the strategies make money.
* Each model is a deliberately simple version (listed under "What it leaves out" in DATA_REQUEST.md). Warrants, converts, market making and
  futures arbitrage in particular are dominated by execution details these models only approximate.
* Data quality decides everything here: survivorship (failed mergers, delisted stocks), point-in-time fundamentals (`filing_date`),
  stale ETF NAVs, and tick-data timestamps are the usual ways a backtest lies.
* Educational research code, not investment advice.
