import React, { useEffect, useState } from 'react'
import {
  View, Text, ScrollView, TouchableOpacity,
  StyleSheet, ActivityIndicator
} from 'react-native'
import { useTheme } from '../../theme'
import { fetchMarketHealth } from '../../../services/brisklensService'

const RISK_COLORS = { Low: '#1D9E75', Moderate: '#BA7517', Elevated: '#E07B20', High: '#E24B4A', Danger: '#E24B4A' }
const BADGE = {
  green:  { bg: '#EAF3DE', text: '#27500A' },
  amber:  { bg: '#FAEEDA', text: '#633806' },
  orange: { bg: '#FAEEDA', text: '#854F0B' },
  red:    { bg: '#FCEBEB', text: '#791F1F' },
}

function SignalCard({ signal, title, subtitle, C }) {
  const [open, setOpen] = useState(false)
  if (!signal) return null
  const badge = BADGE[signal.badge_color] || BADGE.amber

  return (
    <TouchableOpacity
      style={[s.signalCard, { backgroundColor: C.card, borderColor: C.border }]}
      onPress={() => setOpen(!open)}
      activeOpacity={0.85}
    >
      <View style={s.signalHeader}>
        <View style={{ flex: 1 }}>
          <Text style={[s.signalTitle, { color: C.text }]}>{title}</Text>
          <Text style={[s.signalSubtitle, { color: C.subtext }]}>{subtitle}</Text>
        </View>
        <View style={{ alignItems: 'flex-end', flexShrink: 0 }}>
          <Text style={[s.signalValue, { color: C.text }]}>{signal.value}</Text>
          <View style={[s.statusBadge, { backgroundColor: badge.bg }]}>
            <Text style={[s.statusText, { color: badge.text }]}>{signal.status}</Text>
          </View>
        </View>
      </View>

      {open && (
        <View style={[s.signalBody, { borderTopColor: C.border }]}>
          <Text style={[s.signalExplain, { color: C.subtext }]}>{signal.explanation}</Text>
          {(signal.data_table || []).map((row, i) => (
            <View key={i} style={[s.dataRow, { borderBottomColor: C.border }, i === signal.data_table.length - 1 && { borderBottomWidth: 0 }]}>
              <Text style={[s.dataKey, { color: C.subtext }]}>{row.key}</Text>
              <Text style={[s.dataVal, { color: C.text }]}>{row.value}</Text>
            </View>
          ))}
          <View style={[s.interpBox, { backgroundColor: badge.bg }]}>
            <Text style={[s.interpTitle, { color: badge.text }]}>What this means</Text>
            <Text style={[s.interpBody, { color: badge.text }]}>{signal.interpretation}</Text>
          </View>
        </View>
      )}
    </TouchableOpacity>
  )
}

export default function MarketHealthScreen() {
  const { theme } = useTheme()
  const C = theme.colors

  const [data, setData]       = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState(null)
  const [mode, setMode]       = useState('simple')

  useEffect(() => {
    fetchMarketHealth()
      .then(setData)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <View style={[s.centre, { backgroundColor: C.background }]}>
      <ActivityIndicator color={C.primary} size="large" />
    </View>
  )

  if (error || !data) return (
    <View style={[s.centre, { backgroundColor: C.background }]}>
      <Text style={{ color: C.negative }}>{error || 'No market data available'}</Text>
    </View>
  )

  const riskColor = RISK_COLORS[data.risk_verdict] || '#E07B20'

  return (
    <View style={[s.container, { backgroundColor: C.background }]}>
      <ScrollView contentContainerStyle={s.scroll}>

        {/* Title */}
        <Text style={[s.pageTitle, { color: C.text }]}>Is the market about to crash?</Text>
        <Text style={[s.pageSubtitle, { color: C.subtext }]}>
          Four signals that actually matter — real numbers, not rumours.
        </Text>

        {/* Simple / Pro toggle */}
        <View style={[s.toggleWrap, { backgroundColor: C.card }]}>
          {['simple', 'pro'].map(m => (
            <TouchableOpacity
              key={m}
              style={[s.toggleBtn, mode === m && { backgroundColor: C.background, borderWidth: 0.5, borderColor: C.border }]}
              onPress={() => setMode(m)}
            >
              <Text style={[s.toggleText, { color: mode === m ? C.text : C.subtext }]}>
                {m === 'simple' ? 'Simple view' : 'Professional'}
              </Text>
            </TouchableOpacity>
          ))}
        </View>

        {/* Risk meter card */}
        <View style={[s.meterCard, { backgroundColor: C.card, borderColor: C.border }]}>
          <View style={s.meterTop}>
            <View>
              <Text style={[s.meterLabel, { color: C.subtext }]}>Overall risk score</Text>
              <Text style={[s.meterScore, { color: C.text }]}>
                {data.risk_score} <Text style={[s.meterMax, { color: C.subtext }]}>/ 100</Text>
              </Text>
            </View>
            <View style={[s.verdictBadge, { backgroundColor: riskColor + '20' }]}>
              <Text style={[s.verdictText, { color: riskColor }]}>{data.risk_verdict}</Text>
            </View>
          </View>
          <View style={[s.meterTrack, { backgroundColor: C.border }]}>
            <View style={[s.meterNeedle, { left: `${data.risk_score}%`, backgroundColor: riskColor }]} />
          </View>
          <View style={s.meterEnds}>
            {['Low risk', 'Moderate', 'High risk'].map(l => (
              <Text key={l} style={[s.meterEnd, { color: C.subtext }]}>{l}</Text>
            ))}
          </View>
          <Text style={[s.meterSummary, { color: C.subtext }]}>
            {mode === 'simple' ? data.overall_summary : data.pro_summary}
          </Text>
        </View>

        {/* Four signals */}
        <Text style={[s.sectionLabel, { color: C.subtext }]}>
          {mode === 'simple' ? 'THE FOUR SIGNALS — TAP TO LEARN MORE' : 'SIGNAL DETAIL'}
        </Text>

        <SignalCard signal={data.signal_pe}          title="How expensive is the market?" subtitle="Price vs actual profits"      C={C} />
        <SignalCard signal={data.signal_yield_curve}  title="Are bond markets worried?"      subtitle="2yr vs 10yr spread"          C={C} />
        <SignalCard signal={data.signal_credit}       title="Are banks lending freely?"       subtitle="Credit conditions"           C={C} />
        <SignalCard signal={data.signal_earnings}     title="Are companies making money?"     subtitle="S&P 500 earnings growth"     C={C} />

        {/* Noise filter */}
        <Text style={[s.sectionLabel, { color: C.subtext, marginTop: 8 }]}>FILTERING THE NOISE</Text>
        <View style={[s.noiseCard, { backgroundColor: C.card, borderColor: C.border }]}>
          <Text style={[s.noiseTitle, { color: C.text }]}>
            These headlines sound scary. They almost never predict anything useful.
          </Text>
          {(data.noise_filter || []).map((item, i) => (
            <View key={i} style={[s.noiseRow, { borderBottomColor: C.border }, i === data.noise_filter.length - 1 && { borderBottomWidth: 0 }]}>
              <View style={[s.noiseDot, { backgroundColor: item.dot_color === 'red' ? '#E24B4A' : '#BA7517' }]} />
              <View style={{ flex: 1 }}>
                <Text style={[s.noiseHeadline, { color: C.text }]}>{item.headline}</Text>
                <Text style={[s.noiseBody, { color: C.subtext }]}>{item.body}</Text>
              </View>
            </View>
          ))}
        </View>

        <Text style={[s.disclaimer, { color: C.subtext }]}>
          Data shown for educational purposes. Connect live data for real-time tracking.
        </Text>
      </ScrollView>
    </View>
  )
}

const s = StyleSheet.create({
  container: { flex: 1 },
  centre: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  scroll: { padding: 16, paddingBottom: 40 },
  pageTitle: { fontSize: 20, fontWeight: '600', marginBottom: 4 },
  pageSubtitle: { fontSize: 13, lineHeight: 18, marginBottom: 16 },
  toggleWrap: { flexDirection: 'row', padding: 3, gap: 3, borderRadius: 8, marginBottom: 14 },
  toggleBtn: { flex: 1, paddingVertical: 7, borderRadius: 6, alignItems: 'center' },
  toggleText: { fontSize: 12, fontWeight: '500' },
  meterCard: { borderRadius: 12, borderWidth: 0.5, padding: 14, marginBottom: 14 },
  meterTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 14 },
  meterLabel: { fontSize: 11, marginBottom: 2 },
  meterScore: { fontSize: 28, fontWeight: '500' },
  meterMax: { fontSize: 14, fontWeight: '400' },
  verdictBadge: { paddingHorizontal: 14, paddingVertical: 5, borderRadius: 20 },
  verdictText: { fontSize: 13, fontWeight: '600' },
  meterTrack: { height: 10, borderRadius: 5, position: 'relative', marginBottom: 6 },
  meterNeedle: { position: 'absolute', width: 14, height: 14, borderRadius: 7, borderWidth: 2.5, borderColor: '#fff', top: -2, marginLeft: -7 },
  meterEnds: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: 10 },
  meterEnd: { fontSize: 10 },
  meterSummary: { fontSize: 12, lineHeight: 18 },
  sectionLabel: { fontSize: 11, fontWeight: '600', letterSpacing: 0.5, marginBottom: 8 },
  signalCard: { borderRadius: 12, borderWidth: 0.5, marginBottom: 10, overflow: 'hidden' },
  signalHeader: { flexDirection: 'row', alignItems: 'center', padding: 14 },
  signalTitle: { fontSize: 13, fontWeight: '500' },
  signalSubtitle: { fontSize: 11, marginTop: 2 },
  signalValue: { fontSize: 14, fontWeight: '600' },
  statusBadge: { paddingHorizontal: 8, paddingVertical: 2, borderRadius: 20, marginTop: 3 },
  statusText: { fontSize: 11, fontWeight: '500' },
  signalBody: { paddingHorizontal: 14, paddingBottom: 14, borderTopWidth: 0.5 },
  signalExplain: { fontSize: 12, lineHeight: 18, marginVertical: 10 },
  dataRow: { flexDirection: 'row', justifyContent: 'space-between', paddingVertical: 5, borderBottomWidth: 0.5 },
  dataKey: { fontSize: 12, flex: 1, paddingRight: 8 },
  dataVal: { fontSize: 12, fontWeight: '500' },
  interpBox: { borderRadius: 8, padding: 10, marginTop: 10 },
  interpTitle: { fontSize: 11, fontWeight: '600', marginBottom: 4 },
  interpBody: { fontSize: 12, lineHeight: 18 },
  noiseCard: { borderRadius: 12, borderWidth: 0.5, padding: 14, marginBottom: 14 },
  noiseTitle: { fontSize: 13, fontWeight: '500', marginBottom: 12 },
  noiseRow: { flexDirection: 'row', alignItems: 'flex-start', gap: 10, paddingVertical: 8, borderBottomWidth: 0.5 },
  noiseDot: { width: 8, height: 8, borderRadius: 4, marginTop: 4, flexShrink: 0 },
  noiseHeadline: { fontSize: 12, fontWeight: '500', marginBottom: 2 },
  noiseBody: { fontSize: 11, lineHeight: 16 },
  disclaimer: { fontSize: 11, textAlign: 'center', marginTop: 8 },
})
