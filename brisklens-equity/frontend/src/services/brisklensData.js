// ─── Brisklens Equity — Mock Data ────────────────────────────────────────────
// Use this until your backend is live.
// Replace with real API calls by swapping the functions in brisklensService.js

// Tickers that have reports — app checks this to show "Analysis" vs "Request" button
export const COVERED_TICKERS = ['AAPL', 'NVDA', 'MSFT', 'GOOGL', 'LGEN', 'O', 'MAIN', 'TSM', 'AVGO', 'WMT']

export const MOCK_STOCK_REPORT = {
  ticker: 'NVDA',
  company_name: 'NVIDIA Corporation',
  sector: 'Semiconductor',
  exchange: 'NASDAQ',
  report_date: '2026-06-01',
  price_at_report: 118.50,
  rating: 'Buy',
  price_target: 155.00,
  signal_count: '3/3',
  signal_direction: 'up',
  meter_position: 'Undervalued',
  simple_headline: 'AI infrastructure spend keeps NVIDIA in pole position',
  simple_why: 'NVIDIA dominates the GPU market for AI training and inference. Every major hyperscaler is spending billions on their chips — and that pipeline looks solid for 2–3 years.',
  simple_getting: [
    'Exposure to the #1 AI hardware trend with a proven market leader',
    'Trading at a discount to its 3-year average P/E multiple',
    'Strong balance sheet — $26B cash, minimal debt',
    'Data centre revenue growing 120%+ year on year'
  ],
  simple_watch: [
    'Blackwell GPU ramp — Q2 2026 shipment volumes will set the tone',
    'Hyperscaler capex guidance — any cuts hit NVDA hard and fast',
    'China export restrictions remain an overhang on ~15% of revenue'
  ],
  simple_exit: [
    'Gross margin drops below 70% for two consecutive quarters',
    'Any hyperscaler announces major pivot away from NVIDIA GPUs',
    'Data centre revenue growth falls below 30% YoY'
  ],
  layer1: {
    title: 'Dominant moat in AI infrastructure',
    body: 'NVIDIA designs the GPUs that power AI model training and inference. CUDA — their proprietary software stack — creates deep switching costs. Competitors (AMD, Intel) are 2–3 years behind on both hardware and software ecosystem.',
    moat: 'CUDA software lock-in + architectural lead in transformer workloads',
    macro_drivers: ['AI capex cycle', 'Hyperscaler spending', 'Sovereign AI build-outs', 'Export control policy'],
    management: 'Jensen Huang — founder-led, exceptional capital allocator, strong R&D reinvestment track record.',
    tags_green: ['CUDA moat', 'Market leader', 'Founder-led', 'Data centre tailwind'],
    tags_amber: ['China export risk', 'Cyclical exposure', 'Valuation premium']
  },
  layer2: {
    dupont: {
      op_margin: 61.1,
      asset_turnover: 0.89,
      leverage: 1.42,
      roe: 77.3,
      note: null
    },
    ratios: [
      { metric: 'Revenue growth YoY', value: '+122%', period: 'FY2026' },
      { metric: 'Gross margin', value: '78.4%', period: 'FY2026' },
      { metric: 'FCF yield', value: '2.8%', period: 'TTM' },
      { metric: 'P/E ratio', value: '38×', period: 'Forward' },
      { metric: 'EV/EBITDA', value: '32×', period: 'Forward' },
    ],
    red_flags: ['Valuation pricing in significant continued growth', 'China revenue exposure ~15%']
  },
  layer3: {
    drivers: [
      'Blackwell GPU shipment volumes — H1 2026 ramp pace',
      'Hyperscaler AI capex budgets — MSFT, GOOGL, META, AMZN',
      'Sovereign AI and enterprise inference adoption'
    ],
    forecast: [
      { metric: 'Revenue ($B)', fy1: '130', fy2: '158', fy3: '182' },
      { metric: 'EPS ($)', fy1: '2.95', fy2: '3.80', fy3: '4.60' },
      { metric: 'Gross margin', fy1: '77%', fy2: '76%', fy3: '75%' },
    ],
    key_assumption: 'Hyperscaler AI capex sustains $250B+ annually through 2027',
    sensitivity: 'Each 1% change in gross margin = ~$1.5B EBITDA impact'
  },
  layer4: {
    methods: [
      {
        plain_label: 'What are future cash flows worth in today\'s money?',
        technical_name: 'DCF — Discounted Cash Flow',
        price_target: 162,
        bear: 95,
        base: 162,
        bull: 220,
        key_assumption: 'WACC 10%, terminal g 3.5%'
      },
      {
        plain_label: 'How cheap is it vs similar companies?',
        technical_name: 'EV/EBITDA relative',
        price_target: 148,
        bear: 90,
        base: 148,
        bull: 195,
        key_assumption: 'Target 28× forward EBITDA, peer set AMD/AVGO/QCOM'
      },
      {
        plain_label: 'What do investors pay per £1 of earnings?',
        technical_name: 'Forward P/E',
        price_target: 152,
        bear: 100,
        base: 152,
        bull: 200,
        key_assumption: '40× FY2027E EPS of $3.80'
      }
    ],
    convergence: '3/3 methods point upward',
    blended_target: 155,
    upside_pct: 30.8,
    total_return: '+30.8% capital (no dividend)'
  },
  layer5: {
    rationale: 'AI infrastructure spend is structural not cyclical. NVIDIA is the only at-scale supplier with the full hardware + software stack.',
    position_sizing: 'High conviction but high valuation — cap at 8–10% of portfolio. Binary risk on China export policy.',
    catalysts: [
      'Blackwell GPU ramp beats Q2 2026 shipment estimates',
      'New hyperscaler multi-year supply agreements announced',
      'Sovereign AI demand (Middle East, Europe) accelerates'
    ],
    risks: [
      'US tightens China export restrictions further — 15% revenue at risk',
      'Hyperscaler capex guidance cut in Q2 earnings — immediate re-rating',
      'AMD MI400 series gains meaningful data centre market share'
    ],
    exit_if: [
      'Gross margin drops below 70% for two consecutive quarters',
      'Data centre revenue growth falls below 30% YoY',
      'Any major hyperscaler publicly pivots away from NVIDIA GPUs',
      'China revenue exposure exceeds 20% and new restrictions announced'
    ],
    time_horizon: '18–24 months for thesis to play out fully'
  },
  methodology: {
    used: [
      { method: 'DCF', reason: 'Strong FCF generation with visible 5-year growth runway' },
      { method: 'EV/EBITDA', reason: 'Standard for semiconductor sector — allows peer comparison' },
      { method: 'Forward P/E', reason: 'Widely used for growth tech; anchors to earnings trajectory' }
    ],
    excluded: [
      { method: 'DDM', reason: 'Negligible dividend yield — not a dividend stock' },
      { method: 'P/EV', reason: 'Insurance-specific metric, not applicable' },
      { method: 'NAV / P/FFO', reason: 'REIT-specific — not applicable to a technology company' },
      { method: 'DuPont substituted', reason: 'Standard DuPont applied — no substitution needed' }
    ],
    summary: 'Three methods used, all pointing in the same direction. Highest confidence when DCF, relative multiples, and P/E agree — as they do here.',
    assumption_quality_note: '4 REPORTED, 5 ESTIMATED, 6 ASSUMED inputs. Terminal growth rate and WACC are the most sensitive assumed inputs.'
  },
  assumptions: {
    wacc_inputs: [
      { input: 'Risk-free rate (Rf)', value: '4.5%', tag: 'REPORTED', source: 'US 10yr Treasury, Jun 2026' },
      { input: 'Beta (β)', value: '1.65', tag: 'ESTIMATED', source: '5yr monthly vs S&P 500' },
      { input: 'Equity Risk Premium (ERP)', value: '4.8%', tag: 'ASSUMED', source: 'Damodaran US ERP' },
      { input: 'Cost of equity (ke)', value: '12.4%', tag: 'ESTIMATED', source: 'CAPM formula' },
      { input: 'Pre-tax cost of debt', value: '4.2%', tag: 'REPORTED', source: 'Latest bond yield' },
      { input: 'Tax rate', value: '13%', tag: 'REPORTED', source: 'FY2026 effective rate' },
      { input: 'After-tax kd', value: '3.7%', tag: 'ESTIMATED', source: 'Formula' },
      { input: 'Equity weight (E/V)', value: '94%', tag: 'ESTIMATED', source: 'Balance sheet' },
      { input: 'Debt weight (D/V)', value: '6%', tag: 'ESTIMATED', source: 'Balance sheet' },
      { input: 'Formula WACC', value: '11.9%', tag: 'ESTIMATED', source: 'Formula' },
      { input: 'Judgement adjustment', value: '−1.9%', tag: 'ASSUMED', source: 'Quality premium for moat' },
      { input: 'Final WACC', value: '10.0%', tag: 'ASSUMED', source: 'Final' },
    ],
    terminal_inputs: [
      { input: 'Long-run US GDP growth', value: '2.5%', tag: 'ASSUMED', source: 'CBO long-run forecast' },
      { input: 'Tech sector premium', value: '+1.0%', tag: 'ASSUMED', source: 'Secular AI tailwind' },
      { input: 'Final terminal g', value: '3.5%', tag: 'ASSUMED', source: 'Final — below WACC ✓' },
    ],
    fcf_inputs: [
      { input: 'Base FCF per share', value: '$2.65', tag: 'REPORTED', source: 'FY2026 FCF / diluted shares' },
      { input: 'Near-term growth (yr 1–3)', value: '35% p.a.', tag: 'ESTIMATED', source: 'Consensus + hyperscaler capex' },
      { input: 'Key driver', value: 'Blackwell GPU ramp', tag: 'ASSUMED', source: 'Management guidance' },
    ],
    most_sensitive: 'Terminal growth rate — 0.5% change moves price target by ~$12',
    formula_wacc: 11.9,
    judgement_adj: -1.9,
    final_wacc: 10.0,
    final_g: 3.5
  }
}

export const MOCK_MARKET_HEALTH = {
  report_date: '2026-06-01',
  risk_score: 62,
  risk_verdict: 'Elevated',
  overall_summary: 'Markets are stretched but not broken. Earnings are strong, but valuations leave little room for error.',
  pro_summary: 'P/E at 28.4× sits 1.6 standard deviations above the long-run mean. Yield curve has normalised post-inversion but recession lag risk persists into H2 2026. Credit spreads contained at 3.2% HY. Earnings growth of +11.2% YoY provides fundamental support but forward guidance is turning cautious as tariff impacts bite.',
  signal_pe: {
    value: '28.4×',
    status: 'Expensive',
    badge_color: 'orange',
    gauge_pct: 62,
    data_table: [
      { key: 'Current S&P 500 P/E', value: '28.4×' },
      { key: 'Historical average', value: '16–17×' },
      { key: 'Std deviations above mean', value: '+1.6σ' },
      { key: '2000 dotcom peak', value: '44×' },
      { key: '2008 pre-crash', value: '25×' },
      { key: 'Shiller CAPE (10yr)', value: '36.2×' },
    ],
    explanation: 'Price-to-Earnings compares what investors pay for stocks vs what companies actually earn. Think of it as paying £28 for every £1 of annual profit.',
    interpretation: 'Markets priced for perfection. At 28×, any disappointment in earnings hits harder. This doesn\'t predict a crash — markets sustained 25× for years in the late 90s — but the margin of safety is thin.'
  },
  signal_yield_curve: {
    value: '+0.42%',
    status: 'Normal',
    badge_color: 'green',
    gauge_pct: 78,
    data_table: [
      { key: '10yr Treasury yield', value: '4.38%' },
      { key: '2yr Treasury yield', value: '3.96%' },
      { key: 'Spread (10yr − 2yr)', value: '+0.42%' },
      { key: 'Recession signal threshold', value: 'Below 0%' },
      { key: 'Peak inversion 2022–23', value: '−1.07%' },
      { key: 'Historical recession lag', value: '6–18 months post-inversion' },
    ],
    explanation: 'Normally long-term bonds pay more than short-term ones. When this flips (inversion), bond markets are signalling economic trouble ahead.',
    interpretation: 'Curve normalised after deep 2022–23 inversion. Currently healthy. Caution: recessions typically follow un-inversion by 6–18 months — watch into 2026.'
  },
  signal_credit: {
    value: 'Tight',
    status: 'Caution',
    badge_color: 'amber',
    gauge_pct: 65,
    data_table: [
      { key: 'Bank lending standards', value: 'Tightening' },
      { key: 'Consumer credit growth', value: 'Slowing' },
      { key: 'High yield spreads', value: '~3.2%' },
      { key: 'IG credit spreads', value: '~1.1%' },
      { key: 'Fed funds rate', value: '4.25–4.50%' },
    ],
    explanation: 'When banks get stingy — more collateral, more rejections — businesses can\'t borrow to grow and consumers can\'t spend.',
    interpretation: 'Tighter than 2021 but not crisis levels. HY spreads at 3.2% — well below the 8–10% seen in 2008–09. Caution warranted, no alarm bells.'
  },
  signal_earnings: {
    value: '+11.2%',
    status: 'Strong',
    badge_color: 'green',
    gauge_pct: 80,
    data_table: [
      { key: 'EPS growth (year on year)', value: '+11.2%' },
      { key: 'Companies beating estimates', value: '73%' },
      { key: 'Forward guidance tone', value: 'Cautious' },
      { key: 'Analyst 12-month forecast', value: '+8–10%' },
      { key: 'S&P 500 earnings yield', value: '3.5% vs 4.4% bond yield' },
    ],
    explanation: 'If companies keep missing earnings quarter after quarter, prices eventually follow profits down. This is the most fundamental signal.',
    interpretation: 'Genuinely strong — real fundamental support for current prices. Caveat: forward guidance turning cautious as tariffs bite. Watch Q2/Q3 2026 closely.'
  },
  noise_filter: [
    { dot_color: 'red', headline: '"Market up too long — crash due"', body: 'Markets don\'t crash on schedule. Time since last crash predicts nothing.' },
    { dot_color: 'red', headline: '"War will crash the market"', body: 'Markets have survived every war in history. Usually a brief dip, then recovery.' },
    { dot_color: 'red', headline: '"Debt is unsustainable"', body: 'People have said this for 40 years. Markets kept going up.' },
    { dot_color: 'amber', headline: 'Celebrity crash predictions', body: 'Always ask: do they profit if you believe them?' },
    { dot_color: 'amber', headline: 'Specific date predictions', body: '"Crash by October" is unfalsifiable. Nobody times markets with that precision.' },
  ]
}
