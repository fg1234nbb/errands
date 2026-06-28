// ─── Brisklens Service ────────────────────────────────────────────────────────
// Currently uses mock data.
// To switch to live backend: set USE_MOCK = false and set BASE_URL below.

import {
  COVERED_TICKERS,
  MOCK_STOCK_REPORT,
  MOCK_MARKET_HEALTH
} from './brisklensData'

const USE_MOCK = true  // ← flip to false when backend is live
const BASE_URL = 'https://your-api.render.com/api'  // ← your Render URL

// ─── Check if a ticker has a report ──────────────────────────────────────────

export const hasReport = (ticker) => {
  if (!ticker) return false
  return COVERED_TICKERS.includes(ticker.toUpperCase())
}

// ─── Fetch stock report ───────────────────────────────────────────────────────

export const fetchStockReport = async (ticker) => {
  if (USE_MOCK) {
    // Simulate async
    await new Promise(r => setTimeout(r, 300))
    // Return mock with ticker swapped so it always "works"
    return { ...MOCK_STOCK_REPORT, ticker: ticker.toUpperCase() }
  }
  const res = await fetch(`${BASE_URL}/stocks/${ticker.toUpperCase()}`)
  if (!res.ok) throw new Error(`No report found for ${ticker}`)
  return res.json()
}

// ─── Fetch market health ──────────────────────────────────────────────────────

export const fetchMarketHealth = async () => {
  if (USE_MOCK) {
    await new Promise(r => setTimeout(r, 300))
    return MOCK_MARKET_HEALTH
  }
  const res = await fetch(`${BASE_URL}/market`)
  if (!res.ok) throw new Error('Failed to load market health report')
  return res.json()
}

// ─── Submit report request ────────────────────────────────────────────────────

export const submitReportRequest = async ({ ticker, company_name, user_note, contact_email }) => {
  if (USE_MOCK) {
    await new Promise(r => setTimeout(r, 400))
    return { message: `Request submitted for ${ticker}` }
  }
  const res = await fetch(`${BASE_URL}/requests`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ticker, company_name, user_note, contact_email })
  })
  const data = await res.json()
  if (!res.ok) throw new Error(data.error || 'Request failed')
  return data
}

// ─── Fetch popular requests ───────────────────────────────────────────────────

export const fetchPopularRequests = async () => {
  if (USE_MOCK) {
    await new Promise(r => setTimeout(r, 200))
    return {
      requests: [
        { ticker: 'TSLA', company_name: 'Tesla Inc.', vote_count: 12, status: 'in_progress' },
        { ticker: 'AMD',  company_name: 'Advanced Micro Devices', vote_count: 8,  status: 'pending' },
        { ticker: 'AMZN', company_name: 'Amazon.com Inc.', vote_count: 6,  status: 'pending' },
        { ticker: 'META', company_name: 'Meta Platforms', vote_count: 5,  status: 'pending' },
      ]
    }
  }
  const res = await fetch(`${BASE_URL}/requests/popular`)
  return res.json()
}
