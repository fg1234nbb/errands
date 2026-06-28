import axios from 'axios'

// ─── Config ──────────────────────────────────────────────────────────────────
// Replace with your Render URL in production

const BASE_URL = __DEV__
  ? 'http://localhost:3000/api'
  : 'https://your-api.render.com/api'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' }
})

// ─── Stock reports ────────────────────────────────────────────────────────────

// All covered tickers — for watchlist / search
export const fetchStockList = () =>
  api.get('/stocks').then(r => r.data)

// Full report for a ticker
export const fetchStockReport = (ticker) =>
  api.get(`/stocks/${ticker.toUpperCase()}`).then(r => r.data)

// Simple view only — lightweight for cards
export const fetchStockSimple = (ticker) =>
  api.get(`/stocks/${ticker.toUpperCase()}/simple`).then(r => r.data)

// Report history for a ticker
export const fetchStockHistory = (ticker) =>
  api.get(`/stocks/${ticker.toUpperCase()}/history`).then(r => r.data)

// ─── Market health ────────────────────────────────────────────────────────────

export const fetchMarketHealth = () =>
  api.get('/market').then(r => r.data)

export const fetchMarketHistory = () =>
  api.get('/market/history').then(r => r.data)

// ─── Report requests ──────────────────────────────────────────────────────────

// Submit a request for an uncovered ticker
export const submitReportRequest = (data) =>
  api.post('/requests', data).then(r => r.data)

// Top requested tickers — show in "Coming soon" section
export const fetchPopularRequests = () =>
  api.get('/requests/popular').then(r => r.data)

// ─── Error helper ─────────────────────────────────────────────────────────────

export const getErrorMessage = (err) => {
  if (err.response?.data?.error) return err.response.data.error
  if (err.message === 'Network Error') return 'No connection — check your internet'
  if (err.code === 'ECONNABORTED') return 'Request timed out'
  return 'Something went wrong'
}
