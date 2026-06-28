# Monthly Update Workflow
# Brisklens Equity — Step-by-step guide
# Updated: June 2026

---

## Overview

Every month (or after earnings for any covered stock):
1. Run AI prompts → get JSON output
2. POST JSON to your backend API
3. App reads fresh data automatically

Total time: ~30–60 minutes for 15–20 stocks

---

## Step 1 — Stock reports

For each stock in your covered list:

### 1a. Generate the report

Open Claude and paste:

  "Generate report for [TICKER]"

Claude will:
- Search the web for current price, financials, analyst data
- Auto-detect sector and select correct valuation toolkit
- Generate all 5 layers of analysis
- Output structured JSON at the end

### 1b. Copy the JSON

The JSON block appears at the end of the response.
Copy everything between the opening { and closing }.

### 1c. POST to your API

curl -X POST https://your-api.render.com/api/admin/stocks \
  -H "Content-Type: application/json" \
  -H "x-api-key: YOUR_API_KEY" \
  -d '[paste JSON here]'

Or use Postman / Insomnia — create a saved request template
with the headers pre-filled, then just paste the body each time.

### 1d. Verify

GET https://your-api.render.com/api/stocks/[TICKER]
Should return the new report.

---

## Step 2 — Market health report

### 2a. Generate

  "Generate market health report"

Claude will search for current:
- S&P 500 P/E ratio
- Treasury yields (10yr, 2yr)
- High yield credit spreads
- EPS growth data

### 2b. POST

curl -X POST https://your-api.render.com/api/admin/market \
  -H "Content-Type: application/json" \
  -H "x-api-key: YOUR_API_KEY" \
  -d '[paste JSON here]'

---

## Step 3 — Check report requests

### 3a. View pending requests

GET https://your-api.render.com/api/admin/requests?status=pending
  -H "x-api-key: YOUR_API_KEY"

Sorted by vote_count desc — highest demand first.

### 3b. Generate reports for popular tickers

If a ticker has 5+ votes, consider adding it to your covered list.
Generate with the standard stock report prompt.

### 3c. Update request status

After publishing:

curl -X PATCH https://your-api.render.com/api/admin/requests/[ID] \
  -H "Content-Type: application/json" \
  -H "x-api-key: YOUR_API_KEY" \
  -d '{"status": "published", "admin_note": "Added to coverage June 2026"}'

Users who left an email are automatically notified.

---

## Timing recommendations

| Trigger | Action |
|---|---|
| Monthly (1st of month) | Update all 15–20 stock reports |
| Monthly (1st of month) | Update market health report |
| After earnings release | Re-run report for that specific ticker |
| When vote count hits 5+ | Generate report for requested ticker |
| When CEO/major news breaks | Re-run affected ticker immediately |

---

## Postman collection setup

Create a Postman collection "Brisklens Admin" with:

Folder: Stock Reports
  POST Insert stock report
    URL: {{baseUrl}}/api/admin/stocks
    Headers: x-api-key: {{apiKey}}
    Body: raw JSON (paste each time)

Folder: Market Health
  POST Insert market report
    URL: {{baseUrl}}/api/admin/market
    Headers: x-api-key: {{apiKey}}

Folder: Requests
  GET All pending requests
    URL: {{baseUrl}}/api/admin/requests?status=pending
  PATCH Update request status
    URL: {{baseUrl}}/api/admin/requests/:id

Environment variables:
  baseUrl = https://your-api.render.com
  apiKey  = [your key from .env]

---

## Troubleshooting

Report not showing in app:
  → GET /api/stocks/[TICKER] — check report_date is correct
  → Check is_active: true in the response

Validation error on POST:
  → Check required fields: ticker, company_name, sector,
    exchange, report_date, price_at_report, rating, price_target
  → report_date must be "YYYY-MM-DD" format
  → rating must be: Buy / Hold / Sell / Speculative Hold

Email notifications not arriving:
  → Check EMAIL_USER, EMAIL_PASS in Render environment
  → Gmail: ensure App Passwords is enabled, not your account password
  → Check Render logs for email error messages
