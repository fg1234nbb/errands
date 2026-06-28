import { useState, useEffect, useCallback } from 'react'
import { fetchStockReport, fetchStockSimple, getErrorMessage } from '../services/api'

// Full report hook
export const useStockReport = (ticker) => {
  const [data, setData]       = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState(null)

  const load = useCallback(async () => {
    if (!ticker) return
    setLoading(true)
    setError(null)
    try {
      const report = await fetchStockReport(ticker)
      setData(report)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [ticker])

  useEffect(() => { load() }, [load])

  return { data, loading, error, refresh: load }
}

// Simple view hook — lightweight
export const useStockSimple = (ticker) => {
  const [data, setData]       = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState(null)

  useEffect(() => {
    if (!ticker) return
    setLoading(true)
    fetchStockSimple(ticker)
      .then(setData)
      .catch(err => setError(getErrorMessage(err)))
      .finally(() => setLoading(false))
  }, [ticker])

  return { data, loading, error }
}
