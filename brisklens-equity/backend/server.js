require('dotenv').config()
const express    = require('express')
const cors       = require('cors')
const helmet     = require('helmet')
const rateLimit  = require('express-rate-limit')
const { connect } = require('./config/db')
const routes     = require('./routes/index')

const app  = express()
const PORT = process.env.PORT || 3000

// ─── Security middleware ──────────────────────────────────────────────────────

app.use(helmet())

app.use(cors({
  origin: process.env.NODE_ENV === 'production'
    ? ['https://yourdomain.com']   // Replace with your app domain
    : '*',
  methods: ['GET', 'POST', 'PUT', 'PATCH', 'DELETE'],
  allowedHeaders: ['Content-Type', 'x-api-key']
}))

// Rate limiting — applied to all routes
const limiter = rateLimit({
  windowMs: parseInt(process.env.RATE_LIMIT_WINDOW_MS) || 15 * 60 * 1000,  // 15 minutes
  max:      parseInt(process.env.RATE_LIMIT_MAX) || 100,
  standardHeaders: true,
  legacyHeaders:   false,
  message: { error: 'Too many requests — please try again later' }
})
app.use(limiter)

// Stricter limit on report request submissions
const requestLimiter = rateLimit({
  windowMs: 60 * 60 * 1000,  // 1 hour
  max: 5,
  message: { error: 'Too many report requests submitted — please try again later' }
})
app.use('/api/requests', requestLimiter)

// ─── Body parsing ─────────────────────────────────────────────────────────────

app.use(express.json({ limit: '2mb' }))  // Reports are large JSON objects
app.use(express.urlencoded({ extended: true }))

// ─── Routes ───────────────────────────────────────────────────────────────────

app.use('/api', routes)

// 404 handler
app.use((req, res) => {
  res.status(404).json({ error: `Route not found: ${req.method} ${req.path}` })
})

// Global error handler
app.use((err, req, res, next) => {
  console.error(err.stack)
  res.status(500).json({ error: 'Internal server error' })
})

// ─── Start ────────────────────────────────────────────────────────────────────

const start = async () => {
  await connect()
  app.listen(PORT, () => {
    console.log(`Brisklens Equity API running on port ${PORT}`)
    console.log(`Environment: ${process.env.NODE_ENV || 'development'}`)
  })
}

start()
