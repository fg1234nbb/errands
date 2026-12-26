# Data request for altlab models

Put the CSV files for each model in its own folder (e.g. `data/merger_arb/deals.csv`). Check them with `python -m altlab validate <model> --data <folder>`. Templates: `python -m altlab template <model> --out <folder>`.

General rules: UTF-8 CSV with a header row, ISO dates (`YYYY-MM-DD`), `.` as decimal separator, no thousands separators, one currency and unit scale per file, empty cell for missing (never 0). Prices must be real historical data including delisted/dead names wherever relevant. Everything you supply must have been knowable on its date (no restated or back-filled numbers).

## Priority order (easiest/cheapest to hardest)

1. **fx_carry** - free (FRED / central banks)
2. **value_quality** - free via SEC EDGAR + a price source; cleanest to test first
3. **etf_arb** - issuer websites give NAV history for free
4. **swap_spread** - Treasury yields free; swap rates need a vendor
5. **warrant_hedge** - SPAC warrants are the accessible universe
6. **convert_arb** - needs bond prices (vendor/TRACE)
7. **merger_arb** - needs a deal database that INCLUDES failed deals
8. **futures_basis** - needs futures settlements + dividend yield
9. **market_making** - needs L1 quotes + trades (paid tick data)


---

## Warrant hedging (Thorp-Kassouf)  (`warrant_hedge`)

**Idea.** Ed Thorp and Sheen Kassouf (1967, 'Beat the Market') showed warrants are often mispriced against their stock. Buy the cheap warrant and short the right number of shares (the hedge ratio, i.e. the option delta) so stock moves cancel; you keep the mispricing plus convexity profit as the warrant converges to fair value. Rich warrants are the mirror image.

**What it leaves out.** European Black-Scholes, realised volatility, no dilution adjustment, no early-exercise value, no call/redemption clause, continuous dividend yield, daily delta re-hedge at the close.

**Parameters you can tune** (`-p name=value`): `vol_window`=60, `vol_floor`=0.15, `entry`=0.12, `exit`=0.03, `stop`=0.6, `allow_short`=True, `min_days`=30, `max_positions`=10, `max_gross_per_position`=2.0, `cost_bps`=60.0, `borrow_bps`=500.0, `rate`=0.02, `vol_override`=None

### Files needed

#### `stock_prices.csv` (REQUIRED, daily)
Daily closing prices of the underlying stocks.

| column | type | required | meaning | example |
|---|---|---|---|---|
| `date` | date | yes | Trading date | 2024-03-15 |
| `ticker` | str | yes | Underlying ticker | ABCD |
| `close` | float (>0) | yes | Closing price per share, split-adjusted but NOT dividend-adjusted | 12.34 |

- Unique key: date, ticker.
- History needed: 2+ years (60 trading days are burned for the volatility estimate)
- Typical sources (suggestions, check licence/availability): Any EOD vendor (Bloomberg, Refinitiv, Polygon, Tiingo, Norgate), Yahoo for rough work

#### `warrant_prices.csv` (REQUIRED, daily)
Daily closing price of each warrant (per warrant).

| column | type | required | meaning | example |
|---|---|---|---|---|
| `date` | date | yes | Trading date | 2024-03-15 |
| `warrant_id` | str | yes | Unique id for the warrant (any string) | ABCD.WS |
| `price` | float (>0) | yes | Closing price per warrant | 2.15 |

- Unique key: date, warrant_id.
- History needed: Whole life of each warrant you want to test
- Typical sources (suggestions, check licence/availability): Bloomberg/Refinitiv; SPAC and rights-issue warrants are the most plentiful modern universe (prices from any EOD vendor that lists .WS tickers)

#### `warrant_terms.csv` (REQUIRED, static)
One row per warrant with its contract terms.

| column | type | required | meaning | example |
|---|---|---|---|---|
| `warrant_id` | str | yes | Matches warrant_prices.csv | ABCD.WS |
| `underlying` | str | yes | Underlying ticker, matches stock_prices.csv | ABCD |
| `strike` | float (>0) | yes | Exercise price per share | 11.50 |
| `expiry` | date | yes | Expiration date | 2028-03-15 |
| `ratio` | float (>0) | yes | Shares received per warrant (e.g. 1, 0.5, 0.25) | 1 |
| `dividend_yield` | float | no | Annual dividend yield of the stock as a decimal | 0.00 |

- Unique key: warrant_id.
- History needed: n/a
- Typical sources (suggestions, check licence/availability): Prospectus / SEC filings (S-1, 8-K for SPACs), vendor reference data

#### `rates.csv` (optional, daily)
Risk-free rate time series. If omitted the `rate` parameter (default 2%) is used.

| column | type | required | meaning | example |
|---|---|---|---|---|
| `date` | date | yes | Date | 2024-03-15 |
| `rate` | float | yes | Annual continuously-compounded risk-free rate as a decimal | 0.045 |

- Typical sources (suggestions, check licence/availability): FRED (DGS3MO etc.)


---

## Convertible-bond arbitrage  (`convert_arb`)

**Idea.** A convertible bond = straight bond + call option on the stock. Hedge funds buy cheap convertibles, short delta shares of the stock, and collect (1) coupon carry, (2) gamma profit from re-hedging as the stock whips around, and (3) richening toward fair value. A close cousin of Thorp's warrant hedging, run at scale by funds in the 1990s-2000s (and a famous victim of the 2005 and 2008 deleveraging).

**What it leaves out.** Bond floor discounts coupons at rate + a constant credit spread; option = BS call on conversion value; no call, put or make-whole features; no credit-option interaction; daily delta re-hedge; coupon accrual added as carry.

**Parameters you can tune** (`-p name=value`): `vol_window`=60, `vol_floor`=0.2, `entry`=0.015, `exit`=0.0, `stop`=0.15, `allow_short`=False, `min_days`=60, `max_positions`=10, `max_gross_per_position`=2.0, `default_spread`=0.03, `cost_bps`=25.0, `borrow_bps`=150.0, `rate`=0.02, `vol_override`=None

### Files needed

#### `stock_prices.csv` (REQUIRED, daily)
Daily closing prices of the underlying stocks.

| column | type | required | meaning | example |
|---|---|---|---|---|
| `date` | date | yes | Trading date | 2024-03-15 |
| `ticker` | str | yes | Underlying ticker | ABCD |
| `close` | float (>0) | yes | Closing price per share, split-adjusted but NOT dividend-adjusted | 12.34 |

- Unique key: date, ticker.
- History needed: 2+ years (60 trading days are burned for the volatility estimate)
- Typical sources (suggestions, check licence/availability): Any EOD vendor (Bloomberg, Refinitiv, Polygon, Tiingo, Norgate), Yahoo for rough work

#### `convertible_prices.csv` (REQUIRED, daily)
Daily clean price of each convertible, quoted per 100 par.

| column | type | required | meaning | example |
|---|---|---|---|---|
| `date` | date | yes | Trading date | 2024-03-15 |
| `bond_id` | str | yes | Unique bond id (ISIN/CUSIP/any string) | XYZ 2.5 2028 |
| `clean_price` | float (>0) | yes | Clean price per 100 par (e.g. 104.25) | 104.25 |

- Unique key: date, bond_id.
- History needed: 3+ years; convertibles trade thinly so expect gaps (forward-filled up to 5 days)
- Typical sources (suggestions, check licence/availability): Bloomberg/Refinitiv; TRACE for US corporate bond prints (convertibles included); broker runs

#### `convertible_terms.csv` (REQUIRED, static)
One row per convertible.

| column | type | required | meaning | example |
|---|---|---|---|---|
| `bond_id` | str | yes | Matches convertible_prices.csv | XYZ 2.5 2028 |
| `underlying` | str | yes | Underlying ticker | XYZ |
| `par` | float (>0) | yes | Face value of one bond (e.g. 1000) | 1000 |
| `coupon_pct` | float | yes | Annual coupon, percent of par (2.5 = 2.5%) | 2.5 |
| `coupon_freq` | int (>0) | yes | Coupons per year (1, 2, 4) | 2 |
| `maturity` | date | yes | Maturity date | 2028-06-15 |
| `conversion_ratio` | float (>0) | yes | Shares received per bond of face value `par` | 15.2 |
| `credit_spread` | float | no | Annual credit spread of the issuer's straight debt as a decimal | 0.04 |
| `dividend_yield` | float | no | Stock dividend yield as decimal | 0.00 |

- Unique key: bond_id.
- Typical sources (suggestions, check licence/availability): Offering memorandum / prospectus; Bloomberg DES

#### `rates.csv` (optional, daily)
Risk-free rate time series (optional; `rate` parameter used otherwise).

| column | type | required | meaning | example |
|---|---|---|---|---|
| `date` | date | yes | Date | 2024-03-15 |
| `rate` | float | yes | Annual cont.-comp. risk-free rate, decimal | 0.045 |

- Typical sources (suggestions, check licence/availability): FRED


---

## Merger (risk) arbitrage  (`merger_arb`)

**Idea.** After a takeover is announced the target trades below the deal value. The arbitrageur buys the target (and, in a stock deal, shorts the acquirer's shares in the exchange ratio) and collects the spread when the deal closes. It is effectively selling insurance against deal failure: many small gains, occasional large losses when a deal breaks.

**What it leaves out.** Enters at the close `entry_lag` trading days after announcement; holds to the recorded resolution date; equal capital per deal (max_deals at once); no bump/competing bids logic; short rebate ignored; idle cash earns `cash_rate`.

**Parameters you can tune** (`-p name=value`): `entry_lag`=1, `min_ann_spread`=0.04, `max_spread`=0.4, `max_deals`=15, `cost_bps`=15.0, `cash_rate`=0.0, `round_trip`=True

### Files needed

#### `stock_prices.csv` (REQUIRED, daily)
Daily closing prices of every target AND acquirer in deals.csv (include the days after delisting if available).

| column | type | required | meaning | example |
|---|---|---|---|---|
| `date` | date | yes | Trading date | 2024-03-15 |
| `ticker` | str | yes | Underlying ticker | ABCD |
| `close` | float (>0) | yes | Closing price per share, split-adjusted but NOT dividend-adjusted | 12.34 |

- Unique key: date, ticker.
- History needed: From a month before the first announcement to the last resolution date
- Typical sources (suggestions, check licence/availability): CRSP / Bloomberg / Refinitiv for delisted names (Yahoo drops delisted tickers, so it cannot test breaks reliably)

#### `deals.csv` (REQUIRED, event)
One row per announced deal, INCLUDING deals that failed. Dropping failed deals ruins the backtest.

| column | type | required | meaning | example |
|---|---|---|---|---|
| `deal_id` | str | yes | Unique id | D001 |
| `target` | str | yes | Target ticker | TGT |
| `acquirer` | str | no | Acquirer ticker; leave blank for all-cash deals or private buyers | ACQ |
| `announce_date` | date | yes | First public announcement date | 2023-02-01 |
| `expected_close` | date | yes | Expected completion date at announcement (used for annualised spread) | 2023-08-01 |
| `cash_per_share` | float | yes | Cash paid per target share (0 for pure stock deals) | 45.00 |
| `exchange_ratio` | float | yes | Acquirer shares per target share (0 for all-cash) | 0 |
| `outcome` | str | yes | How it ended one of: completed, terminated, pending. | completed |
| `resolution_date` | date | no | Date the deal closed or was terminated (blank if pending) | 2023-07-20 |

- Unique key: deal_id.
- History needed: At least 5 years / 100+ deals for meaningful statistics
- Typical sources (suggestions, check licence/availability): SDC Platinum, FactSet Mergers, Bloomberg MA, Refinitiv Deals; free-but-laborious: 8-K press releases on SEC EDGAR


---

## ETF premium/discount arbitrage (index arbitrage)  (`etf_arb`)

**Idea.** An ETF's price should equal the value of its underlying basket (NAV). Authorised participants create or redeem shares when the ETF trades rich or cheap, which pins the price to NAV. The trade: sell a rich ETF and buy its basket (or the reverse) and unwind as the gap closes. True index arbitrage is intraday and latency-driven; this daily model captures the slower part, premium/discount mean-reversion, so it is a conservative research proxy.

**What it leaves out.** Uses official end-of-day NAV, equal capital per ETF, signal at the close and P&L of ETF return minus NAV return the next day(s); no intraday iNAV, no creation unit economics beyond a flat cost.

**Parameters you can tune** (`-p name=value`): `entry_prem`=0.003, `exit_prem`=0.0005, `max_hold`=5, `cost_bps`=6.0, `borrow_bps`=40.0, `gross_per_etf`=None

### Files needed

#### `etf_nav.csv` (REQUIRED, daily)
End-of-day ETF market close and official NAV per share. Use US-domestic-equity or Treasury ETFs first (NAV timing is clean).

| column | type | required | meaning | example |
|---|---|---|---|---|
| `date` | date | yes | Trading date | 2024-03-15 |
| `ticker` | str | yes | ETF ticker | SPY |
| `close` | float (>0) | yes | ETF closing market price | 512.34 |
| `nav` | float (>0) | yes | Official NAV per share for the same date | 512.10 |

- Unique key: date, ticker.
- History needed: 3+ years, 3+ ETFs
- Typical sources (suggestions, check licence/availability): ETF issuer websites (daily NAV/premium-discount history downloads), Bloomberg (NAV, INAV), Morningstar Direct


---

## Index futures cash-and-carry arbitrage (basis trade)  (`futures_basis`)

**Idea.** Futures fair value = spot x exp((r - q) x time-to-expiry). If the future is rich, buy the index (or basket) and sell the future, financing at r and collecting dividends q; if cheap, do the reverse. At expiry the future equals spot, so the mispricing is locked in. This is the original 'index arbitrage' of the 1980s (and the program-trading blamed in 1987).

**What it leaves out.** Continuous compounding, constant per-contract r and q as supplied, closing prices (no intraday), financing at the supplied rate, flat bps cost per leg, hold to expiry or until mispricing closes.

**Parameters you can tune** (`-p name=value`): `entry_thr`=0.002, `exit_thr`=0.0003, `min_days`=3, `max_positions`=3, `cost_bps`=3.0, `hold_to_expiry`=False

### Files needed

#### `futures_basis.csv` (REQUIRED, daily)
Daily futures settlement with matching spot index level, one row per (date, contract).

| column | type | required | meaning | example |
|---|---|---|---|---|
| `date` | date | yes | Trading date | 2024-03-15 |
| `contract` | str | yes | Contract id, e.g. ESM4 | ESM4 |
| `expiry` | date | yes | Final settlement date of the contract | 2024-06-21 |
| `futures_price` | float (>0) | yes | Daily settlement price (index points) | 5120.25 |
| `spot` | float (>0) | yes | Cash index level at the same close (e.g. S&P 500) | 5101.50 |
| `rate` | float | yes | Financing rate to expiry as a continuously compounded decimal (OIS/SOFR/T-bill) | 0.0530 |
| `div_yield` | float | yes | Expected dividend yield to expiry, continuous decimal (implied or forecast) | 0.0135 |

- Unique key: date, contract.
- History needed: Multiple contracts / 3+ years
- Typical sources (suggestions, check licence/availability): CME settlements via your broker/vendor (Barchart, Norgate, Databento, Bloomberg); index level and dividend futures/implied yield from Bloomberg/Refinitiv


---

## Swap-spread / fixed-income relative value (LTCM-style)  (`swap_spread`)

**Idea.** The swap spread = swap rate - Treasury yield of the same maturity. It tends to mean-revert around a level set by bank credit and Treasury supply/demand. A spread-narrowing trade is: receive fixed on a swap, short the Treasury (financed in repo). Long-Term Capital Management ran this and similar convergence trades with ~25x leverage until the 1998 Russian default blew spreads out.

**What it leaves out.** P&L = position x change in spread x modified duration (a constant per tenor) + carry of the spread; leverage is a flat multiple; financing at the repo/OIS basis is a parameter; no convexity, no curve roll.

**Parameters you can tune** (`-p name=value`): `z_window`=252, `entry_z`=1.5, `exit_z`=0.3, `stop_z`=4.0, `cooldown`=20, `leverage`=5.0, `financing_bp`=0.0, `cost_bp_per_trade`=0.5, `tenors`=None

### Files needed

#### `rates.csv` (REQUIRED, daily)
Daily par swap rates and Treasury yields in percent. Add one swap_X and ust_X column pair per tenor (X in 2y,3y,5y,7y,10y,30y).

| column | type | required | meaning | example |
|---|---|---|---|---|
| `date` | date | yes | Trading date | 2024-03-15 |
| `swap_10y` | float | yes | 10y fixed-rate swap rate (SOFR), percent | 3.95 |
| `ust_10y` | float | yes | 10y on-the-run Treasury yield, percent | 4.20 |
| `swap_5y` | float | no | optional: 5y swap rate, percent | 3.90 |
| `ust_5y` | float | no | optional: 5y Treasury yield, percent | 4.15 |
| `swap_2y` | float | no | optional: 2y swap rate | 4.40 |
| `ust_2y` | float | no | optional: 2y Treasury yield | 4.60 |
| `swap_30y` | float | no | optional: 30y swap rate | 3.70 |
| `ust_30y` | float | no | optional: 30y Treasury yield | 4.40 |

- Unique key: date.
- History needed: 10+ years if possible (spread regimes change)
- Typical sources (suggestions, check licence/availability): Bloomberg/Refinitiv (swap rates are licensed; the ICE Swap Rate series previously on FRED was removed, so check what your vendor offers); Treasury yields from FRED (DGS10 etc.) or treasury.gov


---

## Market making (Avellaneda-Stoikov)  (`market_making`)

**Idea.** A market maker posts a bid and an ask and earns the spread when both sides trade, but ends up holding inventory whose value moves. Avellaneda & Stoikov (2008) solve the optimal quotes: shift the 'reservation price' away from mid in proportion to inventory (r = mid - q*gamma*sigma^2*tau, with q in lots and prices in ticks) and set the spread from volatility and order-arrival intensity (delta = gamma*sigma^2*tau + (2/gamma)*ln(1 + gamma/k)). Quote skew pushes inventory back toward zero.

**What it leaves out.** Quotes are refreshed each event (with `latency_events` delay); a quote is filled when a trade prints through it, for `fill_ratio` of the printed size (a crude queue-position proxy); no market impact of our own orders; fixed order size; inventory flattened at the session end at mid minus half-spread.

**Parameters you can tune** (`-p name=value`): `gamma`=0.1, `k`=1.5, `horizon_s`=60.0, `vol_halflife_s`=300.0, `size`=100, `max_inventory`=500, `tick`=0.01, `fill_ratio`=0.3, `latency_events`=1, `maker_fee_bps`=0.0, `capital`=100000.0, `flatten_cost_ticks`=0.5, `min_spread_ticks`=1

### Files needed

#### `ticks.csv` (REQUIRED, tick / L1)
Top-of-book quotes and trade prints for ONE instrument, time-ordered. One row per quote update or trade.

| column | type | required | meaning | example |
|---|---|---|---|---|
| `timestamp` | datetime | yes | Event time (ISO, at least 100 ms resolution, exchange timezone consistent) | 2024-03-15 09:30:00.250 |
| `bid` | float (>0) | yes | Best bid price after this event | 100.01 |
| `ask` | float (>0) | yes | Best ask price after this event | 100.03 |
| `bid_size` | float | no | Best bid size (shares); optional | 500 |
| `ask_size` | float | no | Best ask size (shares); optional | 300 |
| `trade_price` | float | no | Price of a trade print at this event; leave blank on quote-only rows |  |
| `trade_size` | float | no | Size of the trade print |  |
| `trade_side` | str | no | Aggressor: B = buyer-initiated, S = seller-initiated; optional (inferred from prior quote if blank) |  |

- History needed: 20+ trading days of a liquid name
- Typical sources (suggestions, check licence/availability): Databento, Polygon, LOBSTER (Nasdaq ITCH reconstructions), Refinitiv Tick History, Bloomberg B-PIPE history, exchange historical feeds; avoid consolidated 1-second bars - you need quotes AND trades


---

## FX carry trade  (`fx_carry`)

**Idea.** Borrow in low-interest-rate currencies and invest in high-rate ones. Under uncovered interest parity the high-yielder should depreciate enough to cancel the extra interest, but empirically it does not (the 'forward premium puzzle'), so carry earns a premium - compensation for crash risk: carry unwinds violently in a risk-off shock (Aug 1998 yen, 2008, Aug 2024). Implementation: each month go long the top-k yielders and short the bottom-k funders against USD.

**What it leaves out.** Return = spot move + interest differential accrued daily (no forward points, no rollover timing, no deposit-vs-swap basis); equal weight per leg; optional volatility de-gearing.

**Parameters you can tune** (`-p name=value`): `n_long`=3, `n_short`=3, `rebalance`=21, `vol_filter`=True, `vol_window`=60, `vol_quantile`=0.85, `derisk`=0.5, `cost_bps`=3.0, `include`=None

### Files needed

#### `fx_spot.csv` (REQUIRED, daily)
Daily spot exchange rates expressed as USD per 1 unit of each currency (so a rise = currency appreciates vs USD).

| column | type | required | meaning | example |
|---|---|---|---|---|
| `date` | date | yes | Date | 2024-03-15 |
| `currency` | str | yes | ISO code: EUR, JPY, GBP, AUD, NZD, CAD, CHF, NOK, SEK, MXN, ... | AUD |
| `usd_per_unit` | float (>0) | yes | USD per one unit of currency (invert quotes like USDJPY: 1/USDJPY) | 0.6532 |

- Unique key: date, currency.
- History needed: 10+ years, 8+ currencies
- Typical sources (suggestions, check licence/availability): Refinitiv/Bloomberg WM-Reuters fixes, OANDA, Dukascopy, FRED (H.10 daily rates), ECB reference rates

#### `short_rates.csv` (REQUIRED, daily)
Daily short-term interest rates per currency INCLUDING USD (3-month interbank / deposit / OIS - be consistent across currencies).

| column | type | required | meaning | example |
|---|---|---|---|---|
| `date` | date | yes | Date | 2024-03-15 |
| `currency` | str | yes | ISO code; must include USD | AUD |
| `rate` | float | yes | Annual rate as a decimal (0.0435 = 4.35%) | 0.0435 |

- Unique key: date, currency.
- History needed: same as spot
- Typical sources (suggestions, check licence/availability): FRED / OECD / central-bank sites (monthly series work: forward-filled), Bloomberg OIS/deposit curves; match tenor across currencies


---

## Fundamental value + quality (Fama-French HML, Greenblatt, Novy-Marx)  (`value_quality`)

**Idea.** Buy cheap stocks (high book/market, earnings yield, EBIT/EV - Fama & French 1992, Graham, Greenblatt's 'magic formula') that are also profitable (gross profit / assets - Novy-Marx 2013, ROE), and short expensive, low-quality ones. Value and quality are negatively correlated, so combining them is smoother than either alone. The AQR/Dimensional/Fama-French core factor recipe.

**What it leaves out.** Monthly rebalance; fundamentals become usable `lag_days` after the filing date (point-in-time); equal weight top/bottom quantile; optional sector neutrality if a sector column is supplied; no industry-adjusted ratios, no Piotroski F-score.

**Parameters you can tune** (`-p name=value`): `lag_days`=2, `max_age_days`=540, `w_value`=0.5, `w_quality`=0.5, `quantile`=0.2, `gross`=2.0, `sector_neutral`=False, `rebalance`=21, `cost_bps`=10.0, `borrow_bps`=50.0, `min_names`=20

### Files needed

#### `prices.csv` (REQUIRED, daily)
Daily prices per stock: adjusted close for returns and the raw close for market cap.

| column | type | required | meaning | example |
|---|---|---|---|---|
| `date` | date | yes | Trading date | 2024-03-15 |
| `ticker` | str | yes | Ticker (stable id such as PERMNO/ISIN is better than reused tickers) | AAPL |
| `adj_close` | float (>0) | yes | Dividend- and split-adjusted close | 171.37 |
| `close` | float (>0) | yes | Unadjusted close as traded on the date | 172.62 |

- Unique key: date, ticker.
- History needed: 10+ years, 100+ stocks for sensible quintiles (include delisted names!)
- Typical sources (suggestions, check licence/availability): CRSP/Compustat via WRDS, Sharadar, Norgate, Bloomberg, Tiingo, Polygon

#### `fundamentals.csv` (REQUIRED, quarterly)
One row per company per reporting period. Trailing-twelve-month (TTM) flows, period-end balance-sheet items.

| column | type | required | meaning | example |
|---|---|---|---|---|
| `ticker` | str | yes | Matches prices.csv | AAPL |
| `period_end` | date | yes | Fiscal period end | 2023-12-31 |
| `filing_date` | date | yes | Date the numbers became PUBLIC (10-Q/10-K filing or earnings release). Critical for avoiding look-ahead | 2024-02-02 |
| `book_equity` | float | yes | Total shareholders' equity | 62146 |
| `net_income_ttm` | float | yes | Net income, trailing 12 months | 97000 |
| `gross_profit_ttm` | float | yes | Gross profit (revenue - COGS), TTM | 170782 |
| `ebit_ttm` | float | yes | Operating income (EBIT), TTM | 114301 |
| `total_assets` | float (>0) | yes | Total assets | 352583 |
| `total_debt` | float | yes | Short + long term debt | 111088 |
| `cash` | float | yes | Cash and equivalents | 73100 |
| `shares_out` | float (>0) | yes | Shares outstanding (same unit scale as the other items per share, e.g. millions) | 15550 |
| `sector` | str | no | Optional sector label for sector-neutral ranking | Technology |

- Unique key: ticker, period_end.
- History needed: 10+ years
- Typical sources (suggestions, check licence/availability): SEC EDGAR Financial Statement Data Sets (free, has filing dates), Compustat (use the report date RDQ), Sharadar SF1, FactSet, Bloomberg. Keep all amounts in the same currency/unit scale; shares_out x close must equal market cap in that unit
