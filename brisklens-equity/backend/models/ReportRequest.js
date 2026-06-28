const mongoose = require('mongoose')

const ReportRequestSchema = new mongoose.Schema({

  ticker:       { type: String, required: true, uppercase: true, trim: true, maxlength: 10 },
  company_name: { type: String, trim: true, maxlength: 100 },  // optional — user may not know it
  exchange:     { type: String, trim: true, maxlength: 10 },   // optional
  user_note:    { type: String, trim: true, maxlength: 500 },  // why they want it

  // Contact (optional — if user wants to be notified when published)
  contact_email: { type: String, trim: true, lowercase: true },

  // Status tracking
  status: {
    type: String,
    enum: ['pending', 'acknowledged', 'in_progress', 'published', 'declined'],
    default: 'pending'
  },

  // Admin notes (your internal use)
  admin_note: { type: String },

  // Vote count — if multiple users request same ticker
  vote_count: { type: Number, default: 1 },

  // IP for deduplication (hashed — not stored raw)
  ip_hash: String

}, {
  timestamps: true  // createdAt = when requested, updatedAt = when status changed
})

// Index for admin view — sort by votes desc, then date
ReportRequestSchema.index({ status: 1, vote_count: -1, createdAt: -1 })
ReportRequestSchema.index({ ticker: 1 })

module.exports = mongoose.model('ReportRequest', ReportRequestSchema)
