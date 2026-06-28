# Master Equity Report Prompt — v3
# Brisklens Equity Analysis App
# Updated: June 2026

---

## INVOCATION

Say: "Generate report for [TICKER]"

The model auto-detects sector at Step 0, selects the correct
valuation toolkit, and outputs structured JSON at the end.

---

## STEP 0 — AUTO-DETECT SECTOR & VALUATION TOOLKIT

Identify the sector and apply the correct methods:

| Sector | Primary methods | Sector-specific metrics |
|---|---|---|
| REIT (O, VICI, WPC) | NAV, P/FFO, dividend yield | FFO/share, AFFO, NAV/share, occupancy, WAULT |
| BDC (MAIN, ARCC, HTGC) | NAV, P/NAV, NII yield | NII/share, NAV/share, NII dividend cover, non-accrual rate |
| Insurance / Diversified financial (LGEN, Aviva) | P/EV, DDM, P/E | Embedded Value, Solvency II, combined ratio |
| Semiconductor / Hardware (NVDA, TSM, AMD) | DCF, EV/EBITDA, P/E, PEG | Revenue growth, gross margin, data centre mix, capex cycle |
| Big Tech / Platform (MSFT, GOOGL, META) | DCF, EV/FCF, P/E | ARR, cloud growth, operating leverage, buyback yield |
| Consumer staples / Dividend (KO, WMT, PG) | DDM, P/E, EV/EBITDA | Organic volume growth, pricing power, dividend CAGR |
| Energy / Commodities (SHEL, XOM) | EV/EBITDA, DCF, yield | Reserve replacement, breakeven oil price, FCF yield |
| Biotech / Pharma (LLY, PFE) | rNPV, DCF, EV/Sales | Pipeline rNPV, patent cliff exposure |
| Telco / Utilities (VZ, T) | DDM, EV/EBITDA | ARPU, churn, capex intensity |
| Pre-profit growth / EV (LCID, RIVN) | EV/Revenue, prob-weighted DCF, liquidity runway | Gross margin trajectory, cash burn, delivery volume |

Default if no fit: DCF + relative P/E + EV/EBITDA.

---

## OUTPUT FORMAT

Never skip a section. Tag every input:
- [REPORTED] = from published financial statements or market data
- [ESTIMATED] = calculated from reported data
- [ASSUMED] = analyst judgement — most sensitive

---

### LAYER 1 — BUSINESS & INDUSTRY ANALYSIS

- Business model: how does the company make money?
- Competitive moat: pricing power, switching costs, network
  effects, cost advantages, intangibles — assessed honestly
- Industry structure: Porter's 5 forces (1–2 sentences each)
- Key macro drivers
- Management quality: capital allocation, shareholder alignment
- ESG / governance flags if material
- Tags: strengths (green) and risks (amber), 4–6 total

---

### LAYER 2 — HISTORICAL FINANCIAL ANALYSIS

- DuPont: Op margin × Asset turnover × Leverage = RoE
  (REITs: FFO margin × Asset turn × Leverage = ROA)
  (Pre-profit: operating metrics table instead)
- Key ratios table (last 3 years where available)
  Always include: revenue growth, FCF yield, dividend yield,
  dividend coverage + sector-specific from Step 0
- Balance sheet health: debt/equity or debt/EBITDA
- Red flags: margin compression, non-accruals, dilution

---

### LAYER 3 — FORECASTING

- 3 key revenue/earnings drivers for THIS business
- 3-year forecast table:
  | Metric | FY[n]E | FY[n+1]E | FY[n+2]E |
  (FFO/share REITs, NII/share BDCs, EPS default,
  volume + gross margin for pre-profit EV)
- Tag each forecast line [REPORTED/ESTIMATED/ASSUMED]
- Key assumption + sensitivity analysis

---

### LAYER 4 — VALUATION

For each method:
- Plain-English label (what question does this method ask?)
- Technical name + formula inputs
- Base case price target
- Bear / Base / Bull range
- Key assumption + tag

Then:
- Convergence: X/N methods agree [direction]
- Blended price target
- Upside/downside % vs current price
- Total return including dividend yield

---

### WACC BUILD-UP (for any DCF method)

Full decomposition — every input tagged:

Cost of equity (CAPM):
- Risk-free rate (Rf): [value] [REPORTED] — 10yr gilt/treasury, [date]
- Beta (β): [value] [ESTIMATED] — 5yr monthly regression vs [index]
- ERP: [value] [ASSUMED] — Damodaran / Dimson-Marsh-Staunton
- ke = Rf + β × ERP = [result]

Cost of debt:
- Pre-tax cost of debt: [value] [REPORTED/ESTIMATED]
- Tax rate: [value] [REPORTED]
- After-tax kd = pre-tax × (1 − tax) = [result]

Capital structure:
- E/V: [%] [ESTIMATED] — from market-value balance sheet
- D/V: [%] [ESTIMATED]

Final:
- Formula WACC = (E/V × ke) + (D/V × kd) = [result]
- Judgement adjustment: [+/−% and reason] [ASSUMED] or "none"
- Final WACC used: [value]
- Terminal g: [value] [ASSUMED] — must be < WACC

---

### METHODOLOGY TRANSPARENCY BLOCK

Methods used — and why (one sentence each)
Methods excluded — and why (from: DDM, P/E, EV/EBITDA,
  DuPont/RoE, NAV, P/FFO, P/EV, EV/Revenue, rNPV)
Plain-English methodology summary (2 sentences)
Assumption quality: count of REPORTED / ESTIMATED / ASSUMED inputs
Falsification note (pre-profit / high-risk only):
  "Falsification conditions replace price targets as primary
  risk tool for this company."

---

### LAYER 5 — INVESTMENT DECISION

- Rating: Buy / Hold / Sell / Speculative Hold + rationale
- Price target: blended from Layer 4
- Position sizing note
- Catalysts (bullish): 2–3 time-bound events
- Risks (bearish): 2–3 with estimated price impact
- Exit conditions: specific, observable, binary
  Format: "Exit if: [metric] [threshold]"
- Time horizon

---

### SIMPLE VIEW SUMMARY

Signal: [X/N methods agree] [↑ / ↓ / →]
Headline: max 12 words, no jargon
Why it's interesting: 2 sentences, zero terminology
What you're getting: 4 plain-English bullets
  (income, value, safety, growth)
Things to watch: 3 bullets (2 upside, 1 risk)
Meter position: Overvalued / Slightly overvalued / Fair value /
  Slightly undervalued / Undervalued
Exit if (plain English): 3–4 falsification conditions
  rewritten for non-expert

---

## FINAL OUTPUT

After all analysis above, output a single JSON object.
No prose before or after. Exactly this structure:

{
  "ticker": "",
  "company_name": "",
  "sector": "",
  "exchange": "",
  "report_date": "YYYY-MM-DD",
  "price_at_report": 0,
  "rating": "",
  "price_target": 0,
  "signal_count": "",
  "signal_direction": "",
  "meter_position": "",
  "simple_headline": "",
  "simple_why": "",
  "simple_getting": ["", "", "", ""],
  "simple_watch": ["", "", ""],
  "simple_exit": ["", "", ""],
  "layer1": {
    "title": "",
    "body": "",
    "moat": "",
    "porter": {
      "rivalry": "",
      "buyer_power": "",
      "supplier_power": "",
      "new_entrants": "",
      "substitutes": ""
    },
    "macro_drivers": [],
    "management": "",
    "tags_green": [],
    "tags_amber": []
  },
  "layer2": {
    "dupont": {
      "op_margin": 0,
      "asset_turnover": 0,
      "leverage": 0,
      "roe": 0,
      "note": ""
    },
    "ratios": [
      { "metric": "", "value": "", "period": "" }
    ],
    "red_flags": []
  },
  "layer3": {
    "drivers": [],
    "forecast": [
      { "metric": "", "fy1": "", "fy2": "", "fy3": "" }
    ],
    "key_assumption": "",
    "sensitivity": ""
  },
  "layer4": {
    "methods": [
      {
        "plain_label": "",
        "technical_name": "",
        "price_target": 0,
        "bear": 0,
        "base": 0,
        "bull": 0,
        "key_assumption": ""
      }
    ],
    "convergence": "",
    "blended_target": 0,
    "upside_pct": 0,
    "total_return": ""
  },
  "layer5": {
    "rationale": "",
    "position_sizing": "",
    "catalysts": [],
    "risks": [],
    "exit_if": [],
    "time_horizon": ""
  },
  "methodology": {
    "used": [
      { "method": "", "reason": "" }
    ],
    "excluded": [
      { "method": "", "reason": "" }
    ],
    "summary": "",
    "assumption_quality_note": ""
  },
  "assumptions": {
    "wacc_inputs": [
      { "input": "", "value": "", "tag": "", "source": "" }
    ],
    "terminal_inputs": [
      { "input": "", "value": "", "tag": "", "source": "" }
    ],
    "fcf_inputs": [
      { "input": "", "value": "", "tag": "", "source": "" }
    ],
    "most_sensitive": "",
    "formula_wacc": 0,
    "judgement_adj": 0,
    "final_wacc": 0,
    "final_g": 0
  }
}

---

## TONE & STYLE RULES

- Plain-English label before technical name, always
- All assumptions tagged REPORTED / ESTIMATED / ASSUMED
- Excluded methods always listed with plain-English reason
- Falsification conditions specific and observable — never vague
- End with: "For informational purposes only. Not financial advice."
