const mongoose = require('mongoose')

// ─── Sub-schemas ────────────────────────────────────────────────────────────

const ValuationMethodSchema = new mongoose.Schema({
  plain_label:    String,
  technical_name: String,
  price_target:   Number,
  bear:           Number,
  base:           Number,
  bull:           Number,
  key_assumption: String
}, { _id: false })

const AssumptionRowSchema = new mongoose.Schema({
  input:  String,
  value:  String,
  tag:    { type: String, enum: ['REPORTED', 'ESTIMATED', 'ASSUMED'] },
  source: String
}, { _id: false })

// ─── Main schema ────────────────────────────────────────────────────────────

const StockReportSchema = new mongoose.Schema({

  // Identity
  ticker:        { type: String, required: true, uppercase: true, trim: true },
  company_name:  { type: String, required: true },
  sector:        { type: String, required: true },
  exchange:      { type: String, required: true },
  report_date:   { type: Date,   required: true },
  price_at_report: { type: Number, required: true },

  // Top-line signal (Overview screen)
  rating:           { type: String, enum: ['Buy', 'Hold', 'Sell', 'Speculative Hold'], required: true },
  price_target:     { type: Number, required: true },
  signal_count:     String,   // e.g. "4/4"
  signal_direction: { type: String, enum: ['up', 'down', 'neutral'] },
  meter_position:   { type: String, enum: [
    'Overvalued', 'Slightly overvalued', 'Fair value',
    'Slightly undervalued', 'Undervalued'
  ]},

  // Simple view content
  simple_headline: String,
  simple_why:      String,
  simple_getting:  [String],  // 4 bullets
  simple_watch:    [String],  // 3 bullets
  simple_exit:     [String],  // 3-4 exit conditions

  // Layer 1 — Business & industry
  layer1: {
    title:      String,
    body:       String,
    moat:       String,
    porter:     mongoose.Schema.Types.Mixed,  // { rivalry, buyer_power, supplier_power, new_entrants, substitutes }
    macro_drivers: [String],
    management: String,
    tags_green: [String],
    tags_amber: [String]
  },

  // Layer 2 — Historical financials
  layer2: {
    dupont: {
      op_margin:     Number,
      asset_turnover: Number,
      leverage:      Number,
      roe:           Number,
      note:          String   // e.g. "Substituted FFO margin for REITs"
    },
    ratios: [{ metric: String, value: String, period: String }],
    red_flags: [String]
  },

  // Layer 3 — Forecasting
  layer3: {
    drivers:         [String],
    forecast:        [mongoose.Schema.Types.Mixed],  // array of { metric, fy1, fy2, fy3 }
    key_assumption:  String,
    sensitivity:     String
  },

  // Layer 4 — Valuation
  layer4: {
    methods:        [ValuationMethodSchema],
    convergence:    String,
    blended_target: Number,
    upside_pct:     Number,
    total_return:   String
  },

  // Layer 5 — Investment decision
  layer5: {
    rationale:      String,
    position_sizing: String,
    catalysts:      [String],
    risks:          [String],
    exit_if:        [String],
    time_horizon:   String
  },

  // Methodology transparency
  methodology: {
    used:     [{ method: String, reason: String }],
    excluded: [{ method: String, reason: String }],
    summary:  String,
    assumption_quality_note: String
  },

  // Assumptions panel (hidden, Pro view)
  assumptions: {
    wacc_inputs:     [AssumptionRowSchema],
    terminal_inputs: [AssumptionRowSchema],
    fcf_inputs:      [AssumptionRowSchema],
    most_sensitive:  String,
    formula_wacc:    Number,
    judgement_adj:   Number,
    final_wacc:      Number,
    final_g:         Number
  },

  // Meta
  is_active:   { type: Boolean, default: true },  // false = archived
  report_version: { type: Number, default: 1 }

}, {
  timestamps: true  // adds createdAt, updatedAt
})

// ─── Indexes ─────────────────────────────────────────────────────────────────

// Primary lookup: latest report for a ticker
StockReportSchema.index({ ticker: 1, report_date: -1 })

// List all active stocks
StockReportSchema.index({ is_active: 1, report_date: -1 })

// ─── Static helpers ──────────────────────────────────────────────────────────

// Get the latest report for a given ticker
StockReportSchema.statics.getLatest = function (ticker) {
  return this.findOne({ ticker: ticker.toUpperCase() })
    .sort({ report_date: -1 })
}

// Get all tickers that have at least one report
StockReportSchema.statics.getCoveredTickers = function () {
  return this.distinct('ticker', { is_active: true })
}

module.exports = mongoose.model('StockReport', StockReportSchema)
