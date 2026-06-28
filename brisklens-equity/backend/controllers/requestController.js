const crypto = require('crypto')
const validator = require('validator')
const ReportRequest = require('../models/ReportRequest')
const { sendReportRequestNotification, sendReportPublishedNotification } = require('../config/email')

// Hash IP for deduplication without storing raw IPs
const hashIp = (ip) => crypto.createHash('sha256').update(ip + 'brisklens_salt').digest('hex').slice(0, 16)

// ─── Public ──────────────────────────────────────────────────────────────────

// POST /api/requests
// User submits a request for a report on an uncovered stock
const createRequest = async (req, res) => {
  try {
    const { ticker, company_name, exchange, user_note, contact_email } = req.body

    // Validate
    if (!ticker || ticker.length > 10) {
      return res.status(400).json({ error: 'Ticker is required and must be under 10 characters' })
    }
    if (contact_email && !validator.isEmail(contact_email)) {
      return res.status(400).json({ error: 'Invalid email address' })
    }

    const cleanTicker = ticker.toUpperCase().trim()
    const ipHash = hashIp(req.ip || 'unknown')

    // Check for duplicate from same IP in last 24h
    const recentDupe = await ReportRequest.findOne({
      ticker: cleanTicker,
      ip_hash: ipHash,
      createdAt: { $gte: new Date(Date.now() - 24 * 60 * 60 * 1000) }
    })
    if (recentDupe) {
      return res.status(409).json({
        error: 'You already requested this ticker recently',
        request_id: recentDupe._id
      })
    }

    // If ticker already requested by others, increment vote count instead of creating new doc
    const existing = await ReportRequest.findOne({
      ticker: cleanTicker,
      status: { $in: ['pending', 'acknowledged'] }
    })

    if (existing) {
      existing.vote_count += 1
      if (contact_email) {
        existing.contact_email = contact_email
      }
      await existing.save()
      return res.status(200).json({
        message: `Vote added for ${cleanTicker} — now ${existing.vote_count} requests`,
        request_id: existing._id,
        vote_count: existing.vote_count
      })
    }

    // Create new request
    const request = new ReportRequest({
      ticker: cleanTicker,
      company_name,
      exchange,
      user_note,
      contact_email,
      ip_hash: ipHash
    })
    await request.save()

    // Notify you by email
    await sendReportRequestNotification(request)

    res.status(201).json({
      message: `Request submitted for ${cleanTicker}`,
      request_id: request._id
    })
  } catch (err) {
    res.status(500).json({ error: err.message })
  }
}

// GET /api/requests/popular
// Returns top requested tickers — useful to show users what's coming
const getPopularRequests = async (req, res) => {
  try {
    const requests = await ReportRequest
      .find({ status: { $in: ['pending', 'acknowledged', 'in_progress'] } })
      .sort({ vote_count: -1, createdAt: -1 })
      .limit(10)
      .select('ticker company_name vote_count status createdAt')
    res.json({ count: requests.length, requests })
  } catch (err) {
    res.status(500).json({ error: err.message })
  }
}

// ─── Admin ────────────────────────────────────────────────────────────────────

// GET /api/admin/requests
// Full list for your admin view — all statuses, all fields
const adminListRequests = async (req, res) => {
  try {
    const { status, limit = 50, skip = 0 } = req.query
    const filter = status ? { status } : {}
    const requests = await ReportRequest
      .find(filter)
      .sort({ vote_count: -1, createdAt: -1 })
      .limit(parseInt(limit))
      .skip(parseInt(skip))
    const total = await ReportRequest.countDocuments(filter)
    res.json({ total, count: requests.length, requests })
  } catch (err) {
    res.status(500).json({ error: err.message })
  }
}

// PATCH /api/admin/requests/:id
// Update status — e.g. set to "published" after you add the report
const updateRequestStatus = async (req, res) => {
  try {
    const { status, admin_note } = req.body
    const validStatuses = ['pending', 'acknowledged', 'in_progress', 'published', 'declined']
    if (!validStatuses.includes(status)) {
      return res.status(400).json({ error: `Invalid status. Use: ${validStatuses.join(', ')}` })
    }

    const request = await ReportRequest.findByIdAndUpdate(
      req.params.id,
      { status, ...(admin_note && { admin_note }) },
      { new: true }
    )
    if (!request) return res.status(404).json({ error: 'Request not found' })

    // If published, notify the user who left their email
    if (status === 'published' && request.contact_email) {
      await sendReportPublishedNotification(request.contact_email, request.ticker)
    }

    res.json({ message: `Status updated to ${status}`, request })
  } catch (err) {
    res.status(500).json({ error: err.message })
  }
}

module.exports = {
  createRequest,
  getPopularRequests,
  adminListRequests,
  updateRequestStatus
}
