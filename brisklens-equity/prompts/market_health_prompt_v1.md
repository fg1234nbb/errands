# Market Health Report Prompt — v1
# Brisklens Equity Analysis App
# Updated: June 2026

---

## INVOCATION

Say: "Generate market health report"

Searches for current data, generates all four signals,
and outputs structured JSON at the end.

---

## DATA TO SEARCH FOR

Search the web for current values of:
1. S&P 500 P/E ratio (trailing and Shiller CAPE)
2. US 10yr Treasury yield and 2yr Treasury yield
3. High yield (HY) credit spreads and IG credit spreads
4. Fed funds rate (current target)
5. S&P 500 EPS growth (latest quarter, year on year)
6. % of S&P 500 companies beating earnings estimates
7. Forward earnings guidance tone (bullish / neutral / cautious)
8. Senior Loan Officer Survey latest reading

---

## OUTPUT FORMAT

### OVERALL RISK SCORE

Score 0–100 based on this framework:

| Signal | Weight | Green (low risk) | Amber (caution) | Red (high risk) |
|---|---|---|---|---|
| P/E ratio | 30% | Below 18× | 18–26× | Above 26× |
| Yield curve | 25% | Spread > +0.3% | 0 to +0.3% | Negative |
| Credit conditions | 25% | HY spread <4% | 4–7% | >7% |
| Earnings growth | 20% | EPS growth >5% | 0–5% | Negative |

Score each signal 0–100, weight them, sum = overall score.

Verdict mapping:
- 0–30 → Low
- 31–50 → Moderate
- 51–70 → Elevated
- 71–85 → High
- 86–100 → Danger

### FOR EACH SIGNAL

- Current value (specific number)
- Status: Strong / Normal / Caution / Expensive / Danger
- Badge colour: green / amber / orange / red
- Gauge percentage (0–100, where needle sits)
- Data table: 4–6 rows of key numbers with context
- Plain-English explanation: what is this signal? (2–3 sentences)
- Plain-English interpretation: what does THIS reading mean NOW?
  (2–3 sentences, include historical context)

### NOISE FILTER

5 items: 3 red (ignore completely), 2 amber (scepticism warranted)
Each with: headline, 1-sentence debunking

### SIMPLE SUMMARY

2 sentences maximum. Plain English. No jargon.
State the overall picture a non-investor would understand.

### PRO SUMMARY

3–4 sentences. Technical detail. Reference specific numbers.
Note any divergence between signals.

---

## FINAL OUTPUT

Single JSON object. No prose before or after.

{
  "report_date": "YYYY-MM-DD",
  "risk_score": 0,
  "risk_verdict": "",
  "overall_summary": "",
  "pro_summary": "",
  "signal_pe": {
    "value": "",
    "status": "",
    "badge_color": "",
    "gauge_pct": 0,
    "data_table": [
      { "key": "", "value": "" }
    ],
    "explanation": "",
    "interpretation": ""
  },
  "signal_yield_curve": {
    "value": "",
    "status": "",
    "badge_color": "",
    "gauge_pct": 0,
    "data_table": [
      { "key": "", "value": "" }
    ],
    "explanation": "",
    "interpretation": ""
  },
  "signal_credit": {
    "value": "",
    "status": "",
    "badge_color": "",
    "gauge_pct": 0,
    "data_table": [
      { "key": "", "value": "" }
    ],
    "explanation": "",
    "interpretation": ""
  },
  "signal_earnings": {
    "value": "",
    "status": "",
    "badge_color": "",
    "gauge_pct": 0,
    "data_table": [
      { "key": "", "value": "" }
    ],
    "explanation": "",
    "interpretation": ""
  },
  "noise_filter": [
    { "dot_color": "red", "headline": "", "body": "" },
    { "dot_color": "red", "headline": "", "body": "" },
    { "dot_color": "red", "headline": "", "body": "" },
    { "dot_color": "amber", "headline": "", "body": "" },
    { "dot_color": "amber", "headline": "", "body": "" }
  ]
}
