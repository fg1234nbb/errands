// ─── Brisklens Equity Design System ────────────────────────────────────────
// Matches the design built across all app screen mockups

export const Colors = {
  // Backgrounds
  bgPrimary:    '#FFFFFF',
  bgSecondary:  '#F5F5F0',
  bgTertiary:   '#EFEDE8',

  // Text
  textPrimary:   '#1A1A18',
  textSecondary: '#5C5B56',
  textTertiary:  '#9B9A94',

  // Borders
  borderPrimary:   '#D6D4CC',
  borderSecondary: '#E8E6E0',
  borderTertiary:  '#F0EEE8',

  // Signal colours
  green:       '#1D9E75',
  greenLight:  '#EAF3DE',
  greenDark:   '#0F6E56',
  greenText:   '#27500A',
  greenBorder: '#97C459',

  amber:       '#BA7517',
  amberLight:  '#FAEEDA',
  amberDark:   '#854F0B',
  amberText:   '#633806',
  amberBorder: '#FAC775',

  orange:      '#E07B20',
  orangeLight: '#FAEEDA',
  orangeText:  '#854F0B',

  red:         '#E24B4A',
  redLight:    '#FCEBEB',
  redDark:     '#A32D2D',
  redText:     '#791F1F',

  blue:        '#185FA5',
  blueLight:   '#E6F1FB',
  blueMid:     '#378ADD',
  blueText:    '#0C447C',

  purple:      '#3C3489',
  purpleLight: '#EEEDFE',

  teal:        '#085041',
  tealLight:   '#E1F5EE',
  tealMid:     '#5DCAA5',

  // Nav
  navActive:   '#185FA5',
  navInactive: '#9B9A94',
}

export const Typography = {
  // Font sizes
  xs:   11,
  sm:   12,
  base: 13,
  md:   14,
  lg:   16,
  xl:   18,
  xxl:  22,
  xxxl: 28,
  hero: 32,

  // Weights
  regular: '400',
  medium:  '500',
  semibold:'600',
  bold:    '700',
}

export const Spacing = {
  xs:  4,
  sm:  8,
  md:  12,
  lg:  16,
  xl:  20,
  xxl: 24,
  xxxl:32,
}

export const Radius = {
  sm:   6,
  md:   8,
  lg:   12,
  xl:   16,
  full: 999,
}

export const Shadow = {
  card: {
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.06,
    shadowRadius: 4,
    elevation: 2,
  }
}

// Badge colour helper
export const getBadgeStyle = (status) => {
  const map = {
    'Buy':             { bg: Colors.greenLight,  text: Colors.greenText },
    'Strong':          { bg: Colors.greenLight,  text: Colors.greenText },
    'Normal':          { bg: Colors.greenLight,  text: Colors.greenText },
    'Undervalued':     { bg: Colors.greenLight,  text: Colors.greenText },
    'Hold':            { bg: Colors.amberLight,  text: Colors.amberText },
    'Caution':         { bg: Colors.amberLight,  text: Colors.amberText },
    'Moderate':        { bg: Colors.amberLight,  text: Colors.amberText },
    'Elevated':        { bg: Colors.orangeLight, text: Colors.orangeText },
    'Expensive':       { bg: Colors.orangeLight, text: Colors.orangeText },
    'Sell':            { bg: Colors.redLight,    text: Colors.redText },
    'Danger':          { bg: Colors.redLight,    text: Colors.redText },
    'Speculative Hold':{ bg: Colors.amberLight,  text: Colors.amberText },
    'Fair value':      { bg: Colors.bgSecondary, text: Colors.textSecondary },
    'Overvalued':      { bg: Colors.redLight,    text: Colors.redText },
    'High':            { bg: Colors.redLight,    text: Colors.redText },
  }
  return map[status] || { bg: Colors.bgSecondary, text: Colors.textSecondary }
}
