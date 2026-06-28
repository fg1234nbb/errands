# Brisklens Equity — Frontend
# React Native / Expo

## Setup

```bash
cd frontend
npm install
npx expo start
```

## Config

Edit `src/services/api.js` — replace the BASE_URL with your
Render backend URL before building for production.

## Structure

```
src/
├── constants/
│   └── theme.js          — colours, typography, spacing
├── services/
│   └── api.js            — all backend API calls
├── hooks/
│   ├── useReport.js      — stock report data fetching
│   └── useMarket.js      — market health data fetching
├── components/
│   └── common/index.js   — shared UI components
├── screens/
│   ├── WatchlistScreen.js     — stock list + search
│   ├── StockDetailScreen.js   — Overview / Valuation / Report tabs
│   ├── MarketHealthScreen.js  — four macro signals
│   └── RequestReportScreen.js — request uncovered stocks
└── navigation/
    └── AppNavigator.js   — tab + stack navigation
```

## Screens

**Stocks tab**
- WatchlistScreen — all covered tickers, search, ratings
- StockDetailScreen — full analysis with Simple/Pro toggle
  - Overview tab: signal card, metrics, catalysts
  - Valuation tab: method cards, assumptions panel
  - Report tab: all 5 layers + falsification

**Market tab**
- MarketHealthScreen — overall risk score + four signals
- Simple/Pro toggle — plain English vs technical detail
- Tap each signal to expand data table + interpretation

**Request tab**
- RequestReportScreen — submit request for uncovered stocks
- Shows popular requests with vote counts
