const mongoose = require('mongoose')

const SignalSchema = new mongoose.Schema({
  value:       String,   // "28.4x" or "+0.42%" or "Tight"
  status:      String,   // "Strong" | "Normal" | "Caution" | "Expensive" | "Danger"
  badge_color: { type: String, enum: ['green', 'amber', 'orange', 'red'] },
  gauge_pct:   Number,   // 0–100, where the needle sits on the gauge
  data_table:  [{ key: String, value: String }],
  explanation: String,   // plain-English "what is this signal"
  interpretation: String // plain-English "what does this reading mean right now"
}, { _id: false })

const MarketHealthSchema = new mongoose.Schema({

  report_date:    { type: Date, required: true },

  // Overall score
  risk_score:     { type: Number, min: 0, max: 100, required: true },
  risk_verdict:   { type: String, enum: ['Low', 'Moderate', 'Elevated', 'High', 'Danger'], required: true },
  overall_summary: String,   // Simple view — 2 sentences
  pro_summary:     String,   // Pro view — more detailed

  // Four signals
  signal_pe:           SignalSchema,
  signal_yield_curve:  SignalSchema,
  signal_credit:       SignalSchema,
  signal_earnings:     SignalSchema,

  // Noise filter items
  noise_filter: [{
    dot_color: { type: String, enum: ['red', 'amber'] },
    headline:  String,
    body:      String
  }]

}, {
  timestamps: true
})

// Always get the latest
MarketHealthSchema.index({ report_date: -1 })

MarketHealthSchema.statics.getLatest = function () {
  return this.findOne().sort({ report_date: -1 })
}

module.exports = mongoose.model('MarketHealthReport', MarketHealthSchema)
