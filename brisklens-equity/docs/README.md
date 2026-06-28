# Brisklens Equity — Project Documentation
# Version 1.0 · June 2026

---

## Overview

Brisklens Equity is a mobile app providing institutional-quality
stock analysis in a clean, dual-layer interface (Simple / Pro).

Reports are AI-generated monthly using a structured master prompt,
stored in MongoDB, and served via an Express REST API on Render.

---

## Architecture

```
User (React Native app)
        ↕ REST API calls
Express + MongoDB backend (Render)
        ↕ JSON paste
You (monthly: run prompts, copy JSON, POST to admin endpoints)
        ↕ AI prompt
Claude (generates full structured report JSON)
```

No live data feeds required at MVP stage.
All reports are pre-generated and cached in MongoDB.
Live price is the only real-time call (separate lightweight API).

---

## Repository Structure

```
brisklens-equity/
├── backend/
│   ├── server.js              — Express entry point
│   ├── package.json
│   ├── .env.example           — Environment variable template
│   ├── config/
│   │   ├── db.js              — MongoDB connection
│   │   └── email.js           — Nodemailer notifications
│   ├── models/
│   │   ├── StockReport.js     — Full stock analysis schema
│   │   ├── MarketHealthReport.js — Market health schema
│   │   └── ReportRequest.js   — User report requests schema
│   ├── controllers/
│   │   ├── stockController.js
│   │   ├── marketController.js
│   │   └── requestController.js
│   ├── middleware/
│   │   └── auth.js            — API key authentication
│   └── routes/
│       └── index.js           — All routes
├── prompts/
│   ├── equity_report_prompt_v3.md  — Master stock report prompt
│   └── market_health_prompt_v1.md  — Market health prompt
└── docs/
    ├── README.md              — This file
    ├── API.md                 — Full API reference
    ├── WORKFLOW.md            — Monthly update workflow
    └── CALCULATIONS.md        — Valuation methodology & formulas
```

---

## API Endpoints

### Public (no auth)

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/health | Health check |
| GET | /api/stocks | All covered tickers (summary) |
| GET | /api/stocks/:ticker | Full latest report |
| GET | /api/stocks/:ticker/simple | Simple view fields only |
| GET | /api/stocks/:ticker/history | All past reports (summary) |
| GET | /api/market | Latest market health report |
| GET | /api/market/history | Past 12 market reports |
| GET | /api/requests/popular | Top requested uncovered stocks |
| POST | /api/requests | Submit report request |

### Admin (x-api-key header required)

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/admin/stocks | Insert new stock report |
| PUT | /api/admin/stocks/:id | Update report |
| DELETE | /api/admin/stocks/:id | Archive report |
| POST | /api/admin/market | Insert market health report |
| GET | /api/admin/requests | All report requests |
| PATCH | /api/admin/requests/:id | Update request status |

---

## Monthly Workflow

### Stock reports

1. Open Claude
2. Run: "Generate report for [TICKER]"
3. Claude searches web for current data, generates full analysis
4. Copy the JSON block from the output
5. POST to: https://your-api.render.com/api/admin/stocks
   Headers: Content-Type: application/json, x-api-key: [your key]
   Body: [paste JSON]
6. Repeat for each stock in your covered list

### Market health report

1. Run: "Generate market health report"
2. Copy the JSON block
3. POST to: /api/admin/market

### Report requests

- Check /api/admin/requests for new user requests
- Run prompt for popular tickers
- PATCH /api/admin/requests/:id with status "published"
- App auto-notifies user if they left email

---

## Recommended Initial Stock List

| Ticker | Company | Sector |
|---|---|---|
| NVDA | Nvidia | Semiconductor |
| TSM | TSMC | Semiconductor |
| AVGO | Broadcom | Semiconductor |
| MSFT | Microsoft | Big Tech |
| GOOGL | Alphabet | Big Tech |
| AAPL | Apple | Big Tech |
| WMT | Walmart | Consumer staples |
| KO | Coca-Cola | Consumer staples |
| O | Realty Income | REIT |
| VICI | VICI Properties | REIT |
| MAIN | Main Street Capital | BDC |
| LGEN | Legal & General | Insurance |
| MU | Micron | Semiconductor |
| COST | Costco | Consumer staples |
| JNJ | Johnson & Johnson | Healthcare |

Monthly AI cost: ~15 reports × $0.015 = ~$0.23/month

---

## Environment Setup (Render)

1. Create new Web Service on Render
2. Connect GitHub repo
3. Build command: cd backend && npm install
4. Start command: cd backend && node server.js
5. Add environment variables from .env.example
6. MongoDB: use MongoDB Atlas free tier (512MB — plenty for MVP)

---

## Security Notes

- API key protects all write/admin endpoints
- Report request submissions are rate-limited (5/hour per IP)
- IPs are hashed before storage — raw IPs never saved
- CORS restricted to your app domain in production
- No user authentication required (read-only public API)

---

## Future Enhancements (post-MVP)

- [ ] Automated cron: Python script runs prompts + POSTs to API
- [ ] Live price integration (FMP free tier)
- [ ] Push notifications on report updates
- [ ] User watchlists (requires auth layer)
- [ ] Report request voting visible in app
- [ ] Earnings calendar trigger for report refresh
