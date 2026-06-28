const MarketHealthReport = require('../models/MarketHealthReport')

// ─── Public ──────────────────────────────────────────────────────────────────

// GET /api/market
// Returns latest market health report
const getMarketHealth = async (req, res) => {
  try {
    const report = await MarketHealthReport.getLatest()
    if (!report) {
      return res.status(404).json({ error: 'No market health report found' })
    }
    res.json(report)
  } catch (err) {
    res.status(500).json({ error: err.message })
  }
}

// GET /api/market/history
// Returns list of past reports (summary only — no full signal data)
const getMarketHistory = async (req, res) => {
  try {
    const reports = await MarketHealthReport
      .find()
      .sort({ report_date: -1 })
      .select('report_date risk_score risk_verdict overall_summary createdAt')
      .limit(12)  // Last 12 months
    res.json({ count: reports.length, reports })
  } catch (err) {
    res.status(500).json({ error: err.message })
  }
}

// ─── Admin ────────────────────────────────────────────────────────────────────

// POST /api/admin/market
// Insert a new market health report
const createMarketReport = async (req, res) => {
  try {
    const data = req.body
    const required = ['report_date', 'risk_score', 'risk_verdict']
    const missing = required.filter(f => data[f] === undefined)
    if (missing.length) {
      return res.status(400).json({ error: `Missing required fields: ${missing.join(', ')}` })
    }

    const report = new MarketHealthReport(data)
    await report.save()

    res.status(201).json({
      message: 'Market health report created',
      id: report._id,
      report_date: report.report_date,
      risk_score: report.risk_score,
      risk_verdict: report.risk_verdict
    })
  } catch (err) {
    if (err.name === 'ValidationError') {
      return res.status(400).json({ error: err.message })
    }
    res.status(500).json({ error: err.message })
  }
}

module.exports = {
  getMarketHealth,
  getMarketHistory,
  createMarketReport
}
