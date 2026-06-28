const nodemailer = require('nodemailer')

const transporter = nodemailer.createTransport({
  host: process.env.EMAIL_HOST,
  port: parseInt(process.env.EMAIL_PORT) || 587,
  secure: false,
  auth: {
    user: process.env.EMAIL_USER,
    pass: process.env.EMAIL_PASS
  }
})

const sendReportRequestNotification = async (request) => {
  if (!process.env.EMAIL_USER || !process.env.EMAIL_TO) return

  const subject = `[Brisklens] New report request — ${request.ticker}`
  const text = `
New report request received.

Ticker:       ${request.ticker}
Company:      ${request.company_name || 'Not provided'}
Exchange:     ${request.exchange || 'Not provided'}
User note:    ${request.user_note || 'None'}
Contact:      ${request.contact_email || 'Not provided'}
Vote count:   ${request.vote_count}
Requested at: ${request.createdAt}

View all requests in your admin panel.
`.trim()

  try {
    await transporter.sendMail({
      from: `"Brisklens" <${process.env.EMAIL_USER}>`,
      to: process.env.EMAIL_TO,
      subject,
      text
    })
  } catch (err) {
    // Don't fail the request if email fails — just log it
    console.error('Email notification failed:', err.message)
  }
}

const sendReportPublishedNotification = async (email, ticker) => {
  if (!email || !process.env.EMAIL_USER) return

  try {
    await transporter.sendMail({
      from: `"Brisklens" <${process.env.EMAIL_USER}>`,
      to: email,
      subject: `[Brisklens] Report published — ${ticker}`,
      text: `Good news — the analysis report for ${ticker} you requested is now available in the Brisklens app.`
    })
  } catch (err) {
    console.error('Published notification failed:', err.message)
  }
}

module.exports = {
  sendReportRequestNotification,
  sendReportPublishedNotification
}
