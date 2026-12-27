# 15 famous quant strategies - concepts and where each lives in quantlab

Inspired by Scott Patterson's *The Quants*. "Key" is what you pass to the CLI (`python -m quantlab backtest <key>`).
Each strategy is one class (file in `quantlab/strategies/`) with the idea written in its docstring.

| # | Key | Strategy | Who / when | Core idea | Main risk |
|---|-----|----------|-----------|-----------|-----------|
| 1 | `tsmom` | Time-series momentum (trend following / managed futures) | CTAs: Dunn, Winton, Man AHL; Moskowitz-Ooi-Pedersen 2012 | Each asset's own past 12-month return predicts the next months; long winners, short losers, sized to equal risk | Whipsaw in range-bound markets; slow to react at reversals |
| 2 | `xsmom` | Cross-sectional momentum (12-1) | Jegadeesh-Titman 1993; AQR, every quant shop | Buy last year's best stocks, short the worst, skip the latest month | "Momentum crashes" at sharp market rebounds (2009) |
| 3 | `streversal` | Short-term reversal / contrarian | Lehmann 1990, Lo-MacKinlay 1990; Khandani-Lo on Aug 2007 | Last week's losers bounce: you are paid for supplying liquidity | Crowding; the Aug 2007 quant quake; huge turnover/costs |
| 4 | `pairs` | Pairs trading ("APT" desk) | Tartaglia's Automated Proprietary Trading, Morgan Stanley, 1980s; Gatev et al 2006 | Two cointegrated stocks drift apart then converge: short the rich one, buy the cheap one | Relationship breaks permanently (mergers, scandals); crowded |
| 5 | `pcastatarb` | PCA / factor-residual stat-arb (arbitrage pricing theory) | Avellaneda-Lee 2010; Ross' APT 1976 | Strip common factors out of returns; the leftover residual is mean-reverting - trade its z-score | Factor definitions drift; alpha decays fast; needs low costs |
| 6 | `pdt` | Multi-signal ensemble ("PDT" = Process Driven Trading) | Peter Muller, Morgan Stanley PDT | Dozens of modest signals blended by recent evidence into one diversified book | Signal decay; model risk. (Real PDT models are secret - this is the architecture) |
| 7 | `medallion` | Weak-signal ML, short horizon | Renaissance Technologies / Medallion (Simons) | Thousands of tiny statistical edges, combined by regression, traded very often with tight cost control | Our daily-bar toy has none of Renaissance's data/execution - expect no edge |
| 8 | `bab` | Betting against beta / low volatility | Black 1972; Frazzini-Pedersen 2014 (AQR) | Leverage-constrained investors overpay for high-beta stocks; long low-beta (levered) vs short high-beta, beta-neutral | Leverage + rate shocks; crowded in sell-offs |
| 9 | `riskparity` | Risk parity (All Weather) | Bridgewater (Dalio), 1996 | Equal *risk* in stocks/bonds/gold/commodities, levered to a target vol | Stocks and bonds falling together (2022) |
| 10 | `voltarget` | Volatility targeting / managed volatility | Moreira-Muir 2017; target-vol funds, risk-control indices | Cut exposure when vol spikes, raise when calm | Whipsaw: de-risk after the drop, miss the rebound |
| 11 | `turtle` | Turtle / Donchian breakout | Richard Dennis & William Eckhardt, 1983 | Buy 55-day highs, sell 55-day lows, ATR-based sizing, exit on 20-day reversal | Long losing streaks between big trends |
| 12 | `shortvol` | Short volatility / variance risk premium (options) | Dispersion & vol desks; Feb 2018 "Volmageddon" | Implied vol usually exceeds realised vol: sell ATM straddles and collect the gap | Rare violent losses; the payoff is short gamma |
| 13 | `coveredcall` | Covered call / buy-write (BXM); `put_write=True` for PUT index | CBOE BXM, 1986 | Hold the index and sell a monthly ATM call: income now, capped upside | Participates fully in drawdowns, caps rebounds |
| 14 | `curve` | Yield-curve steepener/flattener (swap-style relative value) | Rates desks; LTCM-type relative value | DV01-matched long/short across the curve: bet on shape, not rate level; direction by trend | Curve regime shifts; leverage |
| 15 | `dualmom` | Dual momentum / tactical allocation (GEM) | Gary Antonacci | Hold the stronger of US/international equities; if it trails T-bills, hold bonds | Late signals; few trades means big dependence on timing |

Baseline: `buyhold` (100% SPY) for comparison.

## Famous strategies deliberately NOT coded (and why)

| Strategy | Why not here |
|---|---|
| Warrant / convertible-bond hedging (Ed Thorp & Sheen Kassouf, Princeton-Newport) | Needs warrant/convertible prices and terms; the free feeds don't carry them |
| Merger / risk arbitrage | Needs deal terms and announcement data |
| Index / ETF arbitrage, market making, HFT | Needs intraday/tick data and exchange connectivity; latency is the edge |
| FX carry, swap-spread and basis trades (LTCM) | Needs rates/swap curves, FX forwards; not in Yahoo-type feeds |
| Fundamental value / quality factors | Needs point-in-time fundamentals; a price-only proxy is inside #6 |

## Honest caveats that apply to all backtests here

* Static stock list = survivorship bias (flatters equity strategies). Use point-in-time constituents for serious work.
* Costs are a flat bps per unit traded, plus a 30 bps/yr short borrow fee. Real impact and borrow vary widely, especially for #3, #5, #7.
* Adjusted closes, daily bars: fills happen at the close the signal was computed on.
* Option strategies (#12, #13) price with Black-Scholes using the VIX as a flat implied vol. No skew, no real bid/ask. Illustrative payoffs only.
* A good backtest is a hypothesis, not proof. Test out-of-sample, vary parameters, and paper trade before risking money.
