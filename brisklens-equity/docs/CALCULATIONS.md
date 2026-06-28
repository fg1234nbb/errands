# Valuation Calculations Reference
# Brisklens Equity — Methodology Documentation
# Updated: June 2026

---

## 1. DCF — Discounted Cash Flow

### Formula

Intrinsic Value = Σ [FCFt / (1+WACC)^t] + TV / (1+WACC)^n

Where:
  FCFt = Free cash flow in year t
  WACC = Weighted average cost of capital
  TV   = Terminal value
  n    = Forecast horizon (typically 5 years)

### Terminal Value (Gordon Growth)

TV = FCFn × (1 + g) / (WACC − g)

Constraint: g < WACC always (mathematical requirement)
Rule of thumb: g ≤ long-run nominal GDP growth (2–3%)

### WACC Build-up

WACC = (E/V × ke) + (D/V × kd × (1 − tax))

ke (Cost of equity — CAPM):
  ke = Rf + β × ERP
  Rf  = Risk-free rate (10yr gilt / treasury yield)
  β   = Beta (5yr monthly regression vs index)
  ERP = Equity Risk Premium (Damodaran, typically 4–6%)

kd (After-tax cost of debt):
  kd = pre-tax yield × (1 − corporate tax rate)
  Source: latest bond yield or credit spread + Rf

Capital structure:
  E/V = Market cap / (Market cap + Total debt)
  D/V = Total debt / (Market cap + Total debt)
  Use market values, not book values

Judgement adjustment:
  Formula WACC may be adjusted +/−% for:
  - Execution risk (pre-profit companies)
  - Regulatory uncertainty
  - Illiquidity premium
  Must be flagged [ASSUMED] and explained explicitly

---

## 2. DDM — Dividend Discount Model

### Gordon Growth Model

P = D1 / (ke − g)

Where:
  D1 = Next year expected dividend per share (DPS × (1+g))
  ke = Cost of equity (from CAPM above)
  g  = Long-run dividend growth rate [ASSUMED]

Applicable to: dividend-paying, mature companies (REITs, insurers,
  consumer staples, utilities)
Not applicable to: pre-profit companies, zero/minimal dividend payers

---

## 3. P/E — Price to Earnings Multiple

### Relative P/E

Fair Value = Forecast EPS × Target Multiple

Target multiple = sector/peer average P/E
Peers: select 3–5 comparable companies by sector + size

### PEG Ratio (growth-adjusted P/E)

PEG = P/E / EPS growth rate

PEG < 1 = potentially undervalued relative to growth
PEG > 2 = potentially overvalued relative to growth

Applicable to: earnings-positive growth companies
Not applicable to: negative EPS, REITs (use P/FFO instead)

---

## 4. EV/EBITDA

Enterprise Value = Market cap + Total debt − Cash
EBITDA = Earnings before interest, tax, depreciation, amortisation

Fair Value EV = EBITDA × sector multiple
Equity Value = Fair Value EV − Net debt

Sector reference multiples (approximate):
  Technology: 15–25×
  Consumer staples: 12–18×
  Energy: 6–10×
  Healthcare: 12–20×
  Industrials: 10–14×

Not applicable to: negative EBITDA, financial companies (banks,
  insurers — use book-value methods instead)

---

## 5. P/FFO — Price to Funds From Operations (REITs)

FFO = Net income + Depreciation − Gains on property sales
AFFO = FFO − Recurring capex (maintenance)

P/FFO = Share price / FFO per share

Fair Value = FFO per share × target multiple
REIT sector P/FFO typically 12–18× depending on quality

NAV per share = (Total property value − Total debt) / Shares out
P/NAV = Share price / NAV per share
P/NAV < 1 = trading at discount to net asset value

---

## 6. P/EV — Price to Embedded Value (Insurers)

Embedded Value = Present value of future profits from in-force
  policies + Adjusted net worth

P/EV = Market cap / Embedded Value
P/EV < 1 = trading at discount to economic value
Sector average P/EV typically 0.8–1.2×

---

## 7. P/NAV — Price to Net Asset Value (BDCs)

NAV = Total assets − Total liabilities (at fair value)
NAV per share = NAV / Shares outstanding

P/NAV = Share price / NAV per share
BDCs historically trade at 0.9–1.2× NAV

NII Yield = Net Investment Income per share / Share price
NII coverage = NII per share / Dividend per share
NII coverage > 1.0 = dividend is funded from income, not capital

---

## 8. EV/Revenue — Pre-profit companies

EV/Revenue = Enterprise Value / Annual Revenue

Used when EBITDA and earnings are negative.
Comparable company peer set critical — match stage + sector.

Typical ranges by sector + stage:
  Early-stage SaaS: 5–15×
  Pre-profit EV (Lucid stage): 2–5×
  High-growth tech at scale: 8–15×
  Mature tech: 3–6×

---

## 9. Probability-weighted DCF (pre-profit)

Used for binary-outcome companies (LCID, RIVN, biotech)

1. Build DCF for bull case (company scales successfully)
2. Build DCF for bear case (distress / minimal scale)
3. Assign probabilities (explicit [ASSUMED] inputs)
4. Weighted value = (bull DCF × bull prob) + (bear DCF × bear prob)

Bull prob + Bear prob + Base prob = 100%

---

## 10. DuPont Decomposition

RoE = Net profit margin × Asset turnover × Equity multiplier
    = (Net income / Revenue) × (Revenue / Assets) × (Assets / Equity)

Expanded 5-factor:
RoE = Tax burden × Interest burden × EBIT margin × Asset turn × Leverage

For REITs: substitute FFO margin for net profit margin
For pre-profit: not applicable — use operating metrics instead

---

## Blended Price Target

Equal-weight average of all applicable methods unless:
- One method clearly dominates the sector (e.g. DDM for utilities)
- Methods diverge significantly — explain divergence, don't average blindly
- Pre-profit company — use probability-weighted range, not point estimate

Always show: bear / base / bull range alongside blended target
Never present a point estimate without a range

---

## Assumption Quality Tiers

[REPORTED]  — From published financial statements, market data,
              regulatory filings. Highest reliability.

[ESTIMATED] — Calculated from reported data using standard formulas
              (e.g. WACC from CAPM, EV from market cap + debt).
              Reliable but formula-dependent.

[ASSUMED]   — Analyst judgement. ERP, terminal g, growth rates,
              probability weights. Most sensitive to challenge.
              Always flag explicitly. Two analysts with the same
              reported data can reach different targets through
              different assumed inputs alone.

---

## Falsification Conditions

Every thesis must include specific, observable, binary exit triggers.
Vague conditions ("if fundamentals deteriorate") are not acceptable.

Good examples:
  "Exit if DPS cut > 10%"
  "Exit if gross margin does not improve toward −50% by FY26 end"
  "Exit if Solvency II ratio drops below 170%"
  "Exit if FFO/share misses consensus 2 consecutive quarters"
  "Exit if cash burn accelerates above $1.1B/quarter"
  "Exit if new CEO departs within 12 months of appointment"

Bad examples (too vague):
  "Exit if business deteriorates"
  "If the macro environment worsens"
  "If growth disappoints"
