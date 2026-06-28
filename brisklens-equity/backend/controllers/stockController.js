const StockReport = require('../models/StockReport')

// ─── Public endpoints ────────────────────────────────────────────────────────

// GET /api/stocks
// Returns list of all covered tickers with their latest rating + price target
const listStocks = async (req, res) => {
  try {
    const reports = await StockReport.aggregate([
      { $sort: { report_date: -1 } },
      {
        $group: {
          _id: '$ticker',
          ticker:          { $first: '$ticker' },
          company_name:    { $first: '$company_name' },
          sector:          { $first: '$sector' },
          exchange:        { $first: '$exchange' },
          rating:          { $first: '$rating' },
          price_target:    { $first: '$price_target' },
          price_at_report: { $first: '$price_at_report' },
          signal_count:    { $first: '$signal_count' },
          signal_direction:{ $first: '$signal_direction' },
          meter_position:  { $first: '$meter_position' },
          report_date:     { $first: '$report_date' }
        }
      },
      { $match: { ticker: { $exists: true } } },
      { $sort: { ticker: 1 } }
    ])
    res.json({ count: reports.length, stocks: reports })
  } catch (err) {
    res.status(500).json({ error: err.message })
  }
}

// GET /api/stocks/:ticker
// Returns full latest report for a ticker
const getStockReport = async (req, res) => {
  try {
    const ticker = req.params.ticker.toUpperCase()
    const report = await StockReport.getLatest(ticker)
    if (!report) {
      return res.status(404).json({ error: `No report found for ${ticker}` })
    }
    res.json(report)
  } catch (err) {
    res.status(500).json({ error: err.message })
  }
}

// GET /api/stocks/:ticker/history
// Returns all reports for a ticker — for showing report history
const getStockHistory = async (req, res) => {
  try {
    const ticker = req.params.ticker.toUpperCase()
    const reports = await StockReport
      .find({ ticker })
      .sort({ report_date: -1 })
      .select('ticker report_date rating price_target price_at_report signal_count createdAt')
    res.json({ ticker, count: reports.length, reports })
  } catch (err) {
    res.status(500).json({ error: err.message })
  }
}

// GET /api/stocks/:ticker/simple
// Returns only Simple view fields — lightweight for app overview cards
const getStockSimple = async (req, res) => {
  try {
    const ticker = req.params.ticker.toUpperCase()
    const report = await StockReport
      .findOne({ ticker })
      .sort({ report_date: -1 })
      .select('ticker company_name sector exchange rating price_target price_at_report signal_count signal_direction meter_position simple_headline simple_why simple_getting simple_watch simple_exit report_date')

    if (!report) {
      return res.status(404).json({ error: `No report found for ${ticker}` })
    }
    res.json(report)
  } catch (err) {
    res.status(500).json({ error: err.message })
  }
}

// ─── Admin endpoints (require API key) ──────────────────────────────────────

// POST /api/admin/stocks
// Insert a new report — paste the JSON output from Claude here
const createStockReport = async (req, res) => {
  try {
    const data = req.body

    // Validate required fields
    const required = ['ticker', 'company_name', 'sector', 'exchange', 'report_date', 'price_at_report', 'rating', 'price_target']
    const missing = required.filter(f => !data[f])
    if (missing.length) {
      return res.status(400).json({ error: `Missing required fields: ${missing.join(', ')}` })
    }

    const report = new StockReport(data)
    await report.save()

    res.status(201).json({
      message: `Report created for ${report.ticker}`,
      id: report._id,
      ticker: report.ticker,
      report_date: report.report_date
    })
  } catch (err) {
    if (err.name === 'ValidationError') {
      return res.status(400).json({ error: err.message })
    }
    res.status(500).json({ error: err.message })
  }
}

// PUT /api/admin/stocks/:id
// Update an existing report (corrections)
const updateStockReport = async (req, res) => {
  try {
    const report = await StockReport.findByIdAndUpdate(
      req.params.id,
      { ...req.body, updatedAt: new Date() },
      { new: true, runValidators: true }
    )
    if (!report) return res.status(404).json({ error: 'Report not found' })
    res.json({ message: 'Report updated', report })
  } catch (err) {
    res.status(500).json({ error: err.message })
  }
}

// DELETE /api/admin/stocks/:id
// Soft-delete — sets is_active: false
const archiveStockReport = async (req, res) => {
  try {
    const report = await StockReport.findByIdAndUpdate(
      req.params.id,
      { is_active: false },
      { new: true }
    )
    if (!report) return res.status(404).json({ error: 'Report not found' })
    res.json({ message: `Report archived for ${report.ticker}` })
  } catch (err) {
    res.status(500).json({ error: err.message })
  }
}

module.exports = {
  listStocks,
  getStockReport,
  getStockHistory,
  getStockSimple,
  createStockReport,
  updateStockReport,
  archiveStockReport
}
