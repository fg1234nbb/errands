import React, { useState } from 'react'
import {
  View, Text, StyleSheet, ScrollView, TouchableOpacity,
  SafeAreaView, RefreshControl
} from 'react-native'
import { useMarketHealth } from '../hooks/useMarket'
import {
  Card, SectionLabel, ViewToggle, DataRow,
  LoadingState, ErrorState
} from '../components/common'
import { Colors, Typography, Spacing, Radius } from '../constants/theme'

const RISK_COLORS = {
  Low:      Colors.green,
  Moderate: Colors.amber,
  Elevated: Colors.orange,
  High:     Colors.red,
  Danger:   Colors.red,
}

const BADGE_STYLES = {
  green:  { bg: Colors.greenLight,  text: Colors.greenText },
  amber:  { bg: Colors.amberLight,  text: Colors.amberText },
  orange: { bg: Colors.amberLight,  text: Colors.orangeText },
  red:    { bg: Colors.redLight,    text: Colors.redText },
}

const SignalCard = ({ signal, title, subtitle }) => {
  const [expanded, setExpanded] = useState(false)
  if (!signal) return null
  const badge = BADGE_STYLES[signal.badge_color] || BADGE_STYLES.amber
  const iconMap = { Strong: '💰', Normal: '📈', Caution: '🏦', Expensive: '📊', Danger: '⚠️' }

  return (
    <TouchableOpacity
      style={styles.signalCard}
      onPress={() => setExpanded(!expanded)}
      activeOpacity={0.85}
    >
      <View style={styles.signalHeader}>
        <View style={styles.signalLeft}>
          <View style={[styles.signalIcon, { backgroundColor: badge.bg }]}>
            <Text style={{ fontSize: 16 }}>{iconMap[signal.status] || '📊'}</Text>
          </View>
          <View style={{ flex: 1 }}>
            <Text style={styles.signalTitle}>{title}</Text>
            <Text style={styles.signalSubtitle}>{subtitle}</Text>
          </View>
        </View>
        <View style={{ alignItems: 'flex-end', flexShrink: 0 }}>
          <Text style={styles.signalValue}>{signal.value}</Text>
          <View style={[styles.statusBadge, { backgroundColor: badge.bg }]}>
            <Text style={[styles.statusText, { color: badge.text }]}>{signal.status}</Text>
          </View>
        </View>
      </View>

      {expanded && (
        <View style={styles.signalBody}>
          <Text style={styles.signalExplain}>{signal.explanation}</Text>
          {(signal.data_table || []).map((row, i) => (
            <DataRow
              key={i}
              label={row.key}
              value={row.value}
              last={i === signal.data_table.length - 1}
            />
          ))}
          <View style={[styles.interpBox, { backgroundColor: badge.bg }]}>
            <Text style={[styles.interpTitle, { color: badge.text }]}>What this means</Text>
            <Text style={[styles.interpBody, { color: badge.text }]}>{signal.interpretation}</Text>
          </View>
        </View>
      )}
    </TouchableOpacity>
  )
}

export default function MarketHealthScreen() {
  const { data, loading, error, refresh } = useMarketHealth()
  const [mode, setMode] = useState('simple')
  const [refreshing, setRefreshing] = useState(false)

  const onRefresh = () => {
    setRefreshing(true)
    refresh().finally(() => setRefreshing(false))
  }

  if (loading) return <LoadingState />
  if (error)   return <ErrorState message={error} onRetry={refresh} />
  if (!data)   return <ErrorState message="No market data available" />

  const riskColor = RISK_COLORS[data.risk_verdict] || Colors.amber

  return (
    <SafeAreaView style={styles.container}>
      <ScrollView
        contentContainerStyle={styles.content}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={Colors.blue} />}
      >
        <View style={styles.pageHeader}>
          <View>
            <Text style={styles.pageLabel}>Market health</Text>
            <Text style={styles.pageTitle}>Is the market about to crash?</Text>
          </View>
        </View>
        <Text style={styles.pageSubtitle}>Four signals that actually matter — real numbers, not rumours.</Text>

        <ViewToggle mode={mode} onChange={setMode} />

        {/* Risk meter */}
        <Card>
          <View style={styles.meterTop}>
            <View>
              <Text style={styles.meterLabel}>Overall risk score</Text>
              <Text style={styles.meterScore}>
                {data.risk_score} <Text style={styles.meterScoreMax}>/ 100</Text>
              </Text>
            </View>
            <View style={[styles.verdictBadge, { backgroundColor: riskColor + '20' }]}>
              <Text style={[styles.verdictText, { color: riskColor }]}>{data.risk_verdict}</Text>
            </View>
          </View>
          <View style={styles.meterTrack}>
            <View style={styles.meterGradient} />
            <View style={[styles.needle, { left: `${data.risk_score}%` }]} />
          </View>
          <View style={styles.meterEnds}>
            <Text style={styles.meterEnd}>Low risk</Text>
            <Text style={styles.meterEnd}>Moderate</Text>
            <Text style={styles.meterEnd}>High risk</Text>
          </View>
          <Text style={styles.meterSummary}>
            {mode === 'simple' ? data.overall_summary : data.pro_summary}
          </Text>
        </Card>

        <SectionLabel>
          {mode === 'simple' ? 'The four signals — tap to learn more' : 'Signal detail'}
        </SectionLabel>

        <SignalCard signal={data.signal_pe}          title="How expensive is the market?" subtitle="Price vs actual profits" />
        <SignalCard signal={data.signal_yield_curve}  title="Are bond markets worried?"      subtitle="2yr vs 10yr treasury spread" />
        <SignalCard signal={data.signal_credit}       title="Are banks lending freely?"       subtitle="Credit conditions" />
        <SignalCard signal={data.signal_earnings}     title="Are companies making money?"     subtitle="S&P 500 earnings growth" />

        {/* Noise filter */}
        <SectionLabel>Filtering the noise</SectionLabel>
        <View style={styles.noiseCard}>
          <Text style={styles.noiseTitle}>These headlines sound scary. They almost never predict anything useful.</Text>
          {(data.noise_filter || []).map((item, i) => (
            <View key={i} style={[styles.noiseRow, i === (data.noise_filter.length - 1) && styles.noiseRowLast]}>
              <View style={[styles.noiseDot, { backgroundColor: item.dot_color === 'red' ? Colors.red : Colors.amber }]} />
              <View style={{ flex: 1 }}>
                <Text style={styles.noiseHeadline}>{item.headline}</Text>
                <Text style={styles.noiseBody}>{item.body}</Text>
              </View>
            </View>
          ))}
        </View>

        <Text style={styles.disclaimer}>
          Data shown is for educational purposes. Connect live data sources for real-time tracking.
        </Text>
      </ScrollView>
    </SafeAreaView>
  )
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.bgTertiary },
  content: { padding: Spacing.xl, paddingBottom: Spacing.xxxl },
  pageHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 4 },
  pageLabel: { fontSize: Typography.xs, fontWeight: Typography.medium, color: Colors.textTertiary, letterSpacing: 0.5, textTransform: 'uppercase' },
  pageTitle: { fontSize: Typography.xl, fontWeight: Typography.medium, color: Colors.textPrimary, marginTop: 2 },
  pageSubtitle: { fontSize: Typography.sm, color: Colors.textSecondary, marginBottom: Spacing.lg, lineHeight: 18 },
  meterTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: Spacing.md },
  meterLabel: { fontSize: Typography.xs, color: Colors.textTertiary, marginBottom: 2 },
  meterScore: { fontSize: 28, fontWeight: Typography.medium, color: Colors.textPrimary },
  meterScoreMax: { fontSize: Typography.md, color: Colors.textTertiary, fontWeight: Typography.regular },
  verdictBadge: { paddingHorizontal: 14, paddingVertical: 5, borderRadius: Radius.full },
  verdictText: { fontSize: Typography.sm, fontWeight: Typography.medium },
  meterTrack: { height: 10, borderRadius: 5, backgroundColor: Colors.bgSecondary, position: 'relative', marginBottom: 6 },
  meterGradient: { position: 'absolute', left: 0, right: 0, top: 0, bottom: 0, borderRadius: 5 },
  needle: { position: 'absolute', width: 14, height: 14, borderRadius: 7, backgroundColor: Colors.textPrimary, borderWidth: 2.5, borderColor: Colors.bgPrimary, top: -2, marginLeft: -7 },
  meterEnds: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: Spacing.md },
  meterEnd: { fontSize: Typography.xs, color: Colors.textTertiary },
  meterSummary: { fontSize: Typography.sm, color: Colors.textSecondary, lineHeight: 18 },
  signalCard: { backgroundColor: Colors.bgPrimary, borderRadius: Radius.lg, borderWidth: 0.5, borderColor: Colors.borderSecondary, marginBottom: Spacing.sm, overflow: 'hidden' },
  signalHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', padding: Spacing.lg },
  signalLeft: { flexDirection: 'row', alignItems: 'center', gap: Spacing.sm, flex: 1 },
  signalIcon: { width: 34, height: 34, borderRadius: Radius.md, alignItems: 'center', justifyContent: 'center', flexShrink: 0 },
  signalTitle: { fontSize: Typography.base, fontWeight: Typography.medium, color: Colors.textPrimary },
  signalSubtitle: { fontSize: Typography.xs, color: Colors.textTertiary, marginTop: 2 },
  signalValue: { fontSize: Typography.md, fontWeight: Typography.medium, color: Colors.textPrimary },
  statusBadge: { paddingHorizontal: 8, paddingVertical: 2, borderRadius: Radius.full, marginTop: 3 },
  statusText: { fontSize: Typography.xs, fontWeight: Typography.medium },
  signalBody: { paddingHorizontal: Spacing.lg, paddingBottom: Spacing.lg, borderTopWidth: 0.5, borderTopColor: Colors.borderTertiary },
  signalExplain: { fontSize: Typography.sm, color: Colors.textSecondary, lineHeight: 18, marginVertical: Spacing.sm },
  interpBox: { borderRadius: Radius.sm, padding: Spacing.md, marginTop: Spacing.sm },
  interpTitle: { fontSize: Typography.xs, fontWeight: Typography.medium, marginBottom: 4 },
  interpBody: { fontSize: Typography.sm, lineHeight: 18 },
  noiseCard: { backgroundColor: Colors.bgSecondary, borderRadius: Radius.lg, padding: Spacing.lg, marginBottom: Spacing.md },
  noiseTitle: { fontSize: Typography.base, fontWeight: Typography.medium, color: Colors.textPrimary, marginBottom: Spacing.md },
  noiseRow: { flexDirection: 'row', alignItems: 'flex-start', gap: Spacing.sm, paddingVertical: 8, borderBottomWidth: 0.5, borderBottomColor: Colors.borderTertiary },
  noiseRowLast: { borderBottomWidth: 0 },
  noiseDot: { width: 8, height: 8, borderRadius: 4, marginTop: 4, flexShrink: 0 },
  noiseHeadline: { fontSize: Typography.sm, fontWeight: Typography.medium, color: Colors.textPrimary, marginBottom: 2 },
  noiseBody: { fontSize: Typography.xs, color: Colors.textSecondary, lineHeight: 16 },
  disclaimer: { fontSize: Typography.xs, color: Colors.textTertiary, textAlign: 'center', marginTop: Spacing.md },
})
