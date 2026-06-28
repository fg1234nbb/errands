const express = require('express')
const router = express.Router()
const { apiKeyAuth } = require('../middleware/auth')

const stockCtrl   = require('../controllers/stockController')
const marketCtrl  = require('../controllers/marketController')
const requestCtrl = require('../controllers/requestController')

// ─────────────────────────────────────────────────────────────────────────────
// PUBLIC — no auth required
// ─────────────────────────────────────────────────────────────────────────────

// Stock reports
router.get('/stocks',                  stockCtrl.listStocks)
router.get('/stocks/:ticker',          stockCtrl.getStockReport)
router.get('/stocks/:ticker/history',  stockCtrl.getStockHistory)
router.get('/stocks/:ticker/simple',   stockCtrl.getStockSimple)

// Market health
router.get('/market',          marketCtrl.getMarketHealth)
router.get('/market/history',  marketCtrl.getMarketHistory)

// Report requests
router.post('/requests',          requestCtrl.createRequest)
router.get('/requests/popular',   requestCtrl.getPopularRequests)

// Health check
router.get('/health', (req, res) => res.json({
  status: 'ok',
  timestamp: new Date().toISOString(),
  version: '1.0.0'
}))

// ─────────────────────────────────────────────────────────────────────────────
// ADMIN — API key required
// ─────────────────────────────────────────────────────────────────────────────

// Stock reports
router.post('/admin/stocks',         apiKeyAuth, stockCtrl.createStockReport)
router.put('/admin/stocks/:id',      apiKeyAuth, stockCtrl.updateStockReport)
router.delete('/admin/stocks/:id',   apiKeyAuth, stockCtrl.archiveStockReport)

// Market health
router.post('/admin/market',         apiKeyAuth, marketCtrl.createMarketReport)

// Report requests
router.get('/admin/requests',        apiKeyAuth, requestCtrl.adminListRequests)
router.patch('/admin/requests/:id',  apiKeyAuth, requestCtrl.updateRequestStatus)

module.exports = router
