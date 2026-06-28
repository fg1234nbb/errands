// Simple API key middleware for write endpoints
// Public GET endpoints don't need this

const apiKeyAuth = (req, res, next) => {
  const key = req.headers['x-api-key']
  if (!key || key !== process.env.API_KEY) {
    return res.status(401).json({ error: 'Unauthorised — invalid or missing API key' })
  }
  next()
}

module.exports = { apiKeyAuth }
