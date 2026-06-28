import React, { useState } from 'react'
import {
  View, Text, StyleSheet, ScrollView, TouchableOpacity,
  SafeAreaView, RefreshControl
} from 'react-native'
import { Ionicons } from '@expo/vector-icons'
import { useStockReport } from '../hooks/useReport'
import {
  Badge, Card, SectionLabel, ViewToggle, DataRow,
  Divider, LoadingState, ErrorState
} from '../components/common'
import { Colors, Typography, Spacing, Radius } from '../constants/theme'

// ─── Tab: Overview ────────────────────────────────────────────────────────────

const OverviewTab = ({ report, mode }) => {
  const upside = report.price_target && report.price_at_report
    ? ((report.price_target / report.price_at_report - 1) * 100).toFixed(1)
    : null

  if (mode === 'simple') {
    return (
      <ScrollView contentContainerStyle={styles.tabContent}>
        {/* Signal card */}
        <Card highlight>
          <View style={styles.signalTop}>
            <View style={styles.signalLeft}>
              <Text style={styles.signalArrow}>↑</Text>
              <Text style={styles.signalAgree}>All signals agree</Text>
            </View>
            <View style={styles.agreeBadge}>
              <Text style={styles.agreeBadgeText}>{report.signal_count}</Text>
            </View>
          </View>
          <Text style={styles.signalHeadline}>{report.simple_headline}</Text>
          <Text style={styles.signalWhy}>{report.simple_why}</Text>
          {/* Meter */}
          <View style={styles.meterTrack}>
            <View style={styles.meterGradient} />
            <View style={[styles.meterNeedle, { left: '72%' }]} />
          </View>
          <View style={styles.meterLabels}>
            <Text style={styles.meterLabel}>Overvalued</Text>
            <Text style={styles.meterLabel}>Fair value</Text>
            <Text style={styles.meterLabel}>Undervalued</Text>
          </View>
        </Card>

        {/* What you're getting */}
        <SectionLabel>What you're getting</SectionLabel>
        <View style={styles.metricsGrid}>
          {(report.simple_getting || []).map((item, i) => (
            <Card key={i} style={styles.metricCard}>
              <Text style={styles.metricText}>{item}</Text>
            </Card>
          ))}
        </View>

        {/* Catalysts */}
        <SectionLabel>Things to watch</SectionLabel>
        <Card>
          {(report.simple_watch || []).map((item, i) => (
            <View key={i} style={[styles.catalystRow, i === (report.simple_watch.length - 1) && styles.catalystRowLast]}>
              <View style={[styles.catalystDot, { backgroundColor: i === (report.simple_watch.length - 1) ? Colors.amber : Colors.green }]} />
              <Text style={styles.catalystText}>{item}</Text>
            </View>
          ))}
        </Card>

        {/* Exit conditions */}
        {report.simple_exit?.length > 0 && (
          <>
            <SectionLabel>Exit if</SectionLabel>
            <Card style={{ backgroundColor: Colors.amberLight }}>
              {report.simple_exit.map((item, i) => (
                <View key={i} style={[styles.catalystRow, i === (report.simple_exit.length - 1) && styles.catalystRowLast]}>
                  <View style={[styles.catalystDot, { backgroundColor: Colors.red }]} />
                  <Text style={[styles.catalystText, { color: Colors.amberDark }]}>{item}</Text>
                </View>
              ))}
            </Card>
          </>
        )}

        <Text style={styles.disclaimer}>For informational purposes only · Not financial advice</Text>
      </ScrollView>
    )
  }

  // Pro mode
  return (
    <ScrollView contentContainerStyle={styles.tabContent}>
      {/* Rating card */}
      <Card highlight>
        <View style={styles.proRatingRow}>
          <View>
            <Text style={styles.proRatingLabel}>Rating</Text>
            <Text style={styles.proRating}>{report.rating}</Text>
          </View>
          <View style={{ alignItems: 'flex-end' }}>
            <Text style={styles.proRatingLabel}>Price target</Text>
            <Text style={styles.proPriceTarget}>{report.price_target}p</Text>
            {upside && (
              <Text style={[styles.proUpside, { color: parseFloat(upside) >= 0 ? Colors.green : Colors.red }]}>
                {parseFloat(upside) >= 0 ? '+' : ''}{upside}% upside
              </Text>
            )}
          </View>
        </View>
      </Card>

      {/* Layer 1 */}
      <SectionLabel>Layer 1 — Business & industry</SectionLabel>
      <Card>
        <Text style={styles.proLayerTitle}>{report.layer1?.title}</Text>
        <Text style={styles.proLayerBody}>{report.layer1?.body}</Text>
        <View style={styles.tagRow}>
          {(report.layer1?.tags_green || []).map((t, i) => (
            <View key={i} style={[styles.tag, { backgroundColor: Colors.greenLight }]}>
              <Text style={[styles.tagText, { color: Colors.greenText }]}>{t}</Text>
            </View>
          ))}
          {(report.layer1?.tags_amber || []).map((t, i) => (
            <View key={i} style={[styles.tag, { backgroundColor: Colors.amberLight }]}>
              <Text style={[styles.tagText, { color: Colors.amberText }]}>{t}</Text>
            </View>
          ))}
        </View>
      </Card>

      {/* Layer 2 — DuPont */}
      <SectionLabel>Layer 2 — DuPont</SectionLabel>
      <Card>
        <View style={styles.dupontRow}>
          {[
            { label: 'Op. margin', val: `${report.layer2?.dupont?.op_margin}%` },
            { label: 'Asset turn.', val: `${report.layer2?.dupont?.asset_turnover}×` },
            { label: 'Leverage', val: `${report.layer2?.dupont?.leverage}×` },
            { label: 'RoE', val: `${report.layer2?.dupont?.roe}%`, highlight: true },
          ].map((item, i) => (
            <React.Fragment key={i}>
              {i > 0 && <Text style={styles.dupontOp}>×</Text>}
              <View style={[styles.dupontBox, item.highlight && styles.dupontBoxHighlight]}>
                <Text style={[styles.dupontVal, item.highlight && { color: Colors.greenDark }]}>{item.val}</Text>
                <Text style={[styles.dupontLabel, item.highlight && { color: Colors.green }]}>{item.label}</Text>
              </View>
            </React.Fragment>
          ))}
        </View>
      </Card>

      {/* Layer 5 — Falsification */}
      <SectionLabel>Exit conditions</SectionLabel>
      <Card highlight style={{ borderColor: Colors.amber }}>
        {(report.layer5?.exit_if || []).map((item, i) => (
          <View key={i} style={[styles.catalystRow, i === (report.layer5.exit_if.length - 1) && styles.catalystRowLast]}>
            <View style={[styles.catalystDot, { backgroundColor: Colors.red }]} />
            <Text style={styles.catalystText}>{item}</Text>
          </View>
        ))}
      </Card>

      <Text style={styles.disclaimer}>For informational purposes only · Not financial advice</Text>
    </ScrollView>
  )
}

// ─── Tab: Valuation ───────────────────────────────────────────────────────────

const ValuationTab = ({ report, mode }) => {
  const [expanded, setExpanded] = useState(null)
  const methods = report.layer4?.methods || []

  if (mode === 'simple') {
    return (
      <ScrollView contentContainerStyle={styles.tabContent}>
        {/* Target band */}
        <Card style={{ backgroundColor: Colors.greenLight }}>
          <View style={styles.targetRow}>
            <View>
              <Text style={[styles.targetLabel, { color: Colors.greenText }]}>Blended price target</Text>
              <Text style={[styles.targetPrice, { color: Colors.greenDark }]}>{report.layer4?.blended_target}p</Text>
            </View>
            <View style={{ alignItems: 'flex-end' }}>
              <Text style={[styles.targetLabel, { color: Colors.greenText }]}>vs today</Text>
              <Text style={[styles.targetUpside, { color: Colors.greenDark }]}>+{report.layer4?.upside_pct?.toFixed(1)}%</Text>
            </View>
          </View>
          <Text style={[styles.totalReturn, { color: Colors.greenText }]}>
            {report.layer4?.total_return}
          </Text>
        </Card>

        <SectionLabel>Tap any card to see how it works</SectionLabel>

        {methods.map((method, i) => (
          <TouchableOpacity
            key={i}
            style={[styles.methodCard, expanded === i && styles.methodCardOpen]}
            onPress={() => setExpanded(expanded === i ? null : i)}
            activeOpacity={0.8}
          >
            <View style={styles.methodTop}>
              <Text style={styles.methodQuestion}>{method.plain_label}</Text>
              <View style={{ alignItems: 'flex-end', flexShrink: 0 }}>
                <Text style={styles.methodPrice}>{method.base}p</Text>
                <Text style={styles.methodUp}>+{((method.base / report.price_at_report - 1) * 100).toFixed(1)}%</Text>
              </View>
            </View>
            <View style={styles.methodSignal}>
              <Text style={{ color: Colors.green, fontSize: 14, fontWeight: '500' }}>↑</Text>
              <Text style={{ fontSize: Typography.sm, color: Colors.greenDark, flex: 1 }}>Points upward</Text>
            </View>
            {expanded === i && (
              <View style={styles.methodExpand}>
                <Divider />
                <View style={[styles.techBadge]}>
                  <Text style={styles.techBadgeText}>{method.technical_name}</Text>
                </View>
                <DataRow label="Bear case" value={`${method.bear}p`} />
                <DataRow label="Base case" value={`${method.base}p`} />
                <DataRow label="Bull case" value={`${method.bull}p`} last />
                <View style={[styles.interpCard, { backgroundColor: Colors.blueLight, marginTop: Spacing.sm }]}>
                  <Text style={[styles.interpText, { color: Colors.blue }]}>{method.key_assumption}</Text>
                </View>
              </View>
            )}
          </TouchableOpacity>
        ))}

        {/* Why these models */}
        <SectionLabel>Why these models?</SectionLabel>
        <Card>
          <Text style={styles.whyTitle}>Every stock gets different tools</Text>
          <Text style={styles.whyBody}>{report.methodology?.summary}</Text>
          {(report.methodology?.excluded || []).slice(0, 3).map((ex, i) => (
            <View key={i} style={styles.excludedRow}>
              <Text style={styles.excludedX}>✗</Text>
              <Text style={styles.excludedText}><Text style={{ textDecorationLine: 'line-through' }}>{ex.method}</Text> — {ex.reason}</Text>
            </View>
          ))}
        </Card>
      </ScrollView>
    )
  }

  // Pro valuation
  return (
    <ScrollView contentContainerStyle={styles.tabContent}>
      {methods.map((method, i) => (
        <Card key={i}>
          <View style={styles.proMethodTop}>
            <View style={{ flex: 1, paddingRight: Spacing.md }}>
              <Text style={styles.proMethodName}>{method.technical_name}</Text>
              <Text style={styles.proMethodBasis}>{method.key_assumption}</Text>
            </View>
            <View style={{ alignItems: 'flex-end' }}>
              <Text style={styles.proMethodPrice}>{method.base}p</Text>
              <Badge label="Buy" style={{ marginTop: 3 }} />
            </View>
          </View>
          <View style={styles.rangeTrack}>
            <View style={[styles.rangeFill, { left: '5%', right: '15%', backgroundColor: Colors.blueLight }]} />
            <View style={[styles.rangeDot, { left: '32%' }]} />
          </View>
          <View style={styles.rangeLabels}>
            <Text style={styles.rangeLabel}>Bear {method.bear}p</Text>
            <Text style={styles.rangeLabel}>Bull {method.bull}p</Text>
          </View>
          {/* Assumptions expandable */}
          <TouchableOpacity
            style={styles.showAssumptionsBtn}
            onPress={() => setExpanded(expanded === i ? null : i)}
          >
            <Text style={styles.showAssumptionsText}>
              {expanded === i ? 'Hide' : 'Show'} assumptions
            </Text>
            <Ionicons
              name={expanded === i ? 'chevron-up' : 'chevron-down'}
              size={14}
              color={Colors.textTertiary}
            />
          </TouchableOpacity>
          {expanded === i && (
            <View style={styles.assumptionsPanel}>
              {(report.assumptions?.wacc_inputs || []).map((row, j) => (
                <View key={j} style={styles.assumptionRow}>
                  <Text style={styles.assumptionKey}>{row.input}</Text>
                  <View style={{ flexDirection: 'row', alignItems: 'center', gap: 5, flexShrink: 0 }}>
                    <View style={[styles.tagBadge, {
                      backgroundColor: row.tag === 'REPORTED' ? Colors.greenLight : row.tag === 'ESTIMATED' ? Colors.amberLight : Colors.blueLight
                    }]}>
                      <Text style={[styles.tagBadgeText, {
                        color: row.tag === 'REPORTED' ? Colors.greenText : row.tag === 'ESTIMATED' ? Colors.amberText : Colors.blueText
                      }]}>{row.tag}</Text>
                    </View>
                    <Text style={styles.assumptionVal}>{row.value}</Text>
                  </View>
                </View>
              ))}
            </View>
          )}
        </Card>
      ))}

      {/* Blended */}
      <Card style={{ backgroundColor: Colors.greenLight }}>
        <View style={styles.targetRow}>
          <View>
            <Text style={[styles.targetLabel, { color: Colors.greenText }]}>Blended target</Text>
            <Text style={[styles.targetPrice, { color: Colors.greenDark }]}>{report.layer4?.blended_target}p</Text>
          </View>
          <View style={{ alignItems: 'flex-end' }}>
            <Text style={[styles.targetUpside, { color: Colors.greenDark }]}>+{report.layer4?.upside_pct?.toFixed(1)}%</Text>
            <Text style={[styles.totalReturn, { color: Colors.greenText }]}>{report.layer4?.total_return}</Text>
          </View>
        </View>
      </Card>
    </ScrollView>
  )
}

// ─── Tab: Report ──────────────────────────────────────────────────────────────

const ReportTab = ({ report, mode }) => (
  <ScrollView contentContainerStyle={styles.tabContent}>
    {[
      { num: '1', label: 'Business & industry', color: Colors.purpleLight, textColor: Colors.purple, content: report.layer1?.body },
      { num: '2', label: 'Historical financials', color: Colors.tealLight, textColor: Colors.teal, content: report.layer2?.red_flags?.join(' · ') },
      { num: '3', label: 'Forecasting', color: Colors.blueLight, textColor: Colors.blue, content: report.layer3?.key_assumption },
      { num: '4', label: 'Valuation', color: Colors.amberLight, textColor: Colors.amber, content: report.layer4?.convergence },
      { num: '5', label: 'Investment decision', color: Colors.greenLight, textColor: Colors.green, content: report.layer5?.rationale },
    ].map((layer, i) => (
      <View key={i} style={styles.layerBlock}>
        <View style={styles.layerHeader}>
          <View style={[styles.layerNum, { backgroundColor: layer.color }]}>
            <Text style={[styles.layerNumText, { color: layer.textColor }]}>{layer.num}</Text>
          </View>
          <Text style={styles.layerLabel}>{layer.label}</Text>
        </View>
        <Text style={styles.layerBody}>{layer.content}</Text>
      </View>
    ))}

    {/* Falsification */}
    <SectionLabel>Exit conditions</SectionLabel>
    <Card style={{ backgroundColor: Colors.amberLight }}>
      <Text style={[styles.proLayerTitle, { color: Colors.amberText, marginBottom: 8 }]}>Falsification conditions</Text>
      {(report.layer5?.exit_if || []).map((item, i) => (
        <View key={i} style={[styles.catalystRow, i === (report.layer5.exit_if.length - 1) && styles.catalystRowLast]}>
          <View style={[styles.catalystDot, { backgroundColor: Colors.red }]} />
          <Text style={[styles.catalystText, { color: Colors.amberDark }]}>{item}</Text>
        </View>
      ))}
    </Card>

    <Text style={styles.disclaimer}>For informational purposes only · Not financial advice</Text>
  </ScrollView>
)

// ─── Main screen ──────────────────────────────────────────────────────────────

const TABS = ['Overview', 'Valuation', 'Report']

export default function StockDetailScreen({ route, navigation }) {
  const { ticker } = route.params
  const { data: report, loading, error, refresh } = useStockReport(ticker)
  const [activeTab, setActiveTab] = useState('Overview')
  const [mode, setMode] = useState('simple')

  if (loading) return <LoadingState />
  if (error)   return <ErrorState message={error} onRetry={refresh} />
  if (!report)  return <ErrorState message="Report not found" />

  return (
    <SafeAreaView style={styles.container}>
      {/* Header */}
      <View style={styles.stockHeader}>
        <TouchableOpacity onPress={() => navigation.goBack()} style={styles.backBtn}>
          <Ionicons name="chevron-back" size={22} color={Colors.textPrimary} />
        </TouchableOpacity>
        <View style={styles.stockHeaderCenter}>
          <View style={styles.tickerRow}>
            <Text style={styles.headerTicker}>{report.ticker}</Text>
            <View style={styles.exchangeBadge}>
              <Text style={styles.exchangeText}>{report.exchange}</Text>
            </View>
          </View>
          <Text style={styles.headerCompany}>{report.company_name}</Text>
        </View>
        <Badge label={report.rating} />
      </View>

      {/* Tab bar */}
      <View style={styles.tabBar}>
        {TABS.map(tab => (
          <TouchableOpacity
            key={tab}
            style={[styles.tab, activeTab === tab && styles.tabActive]}
            onPress={() => setActiveTab(tab)}
          >
            <Text style={[styles.tabText, activeTab === tab && styles.tabTextActive]}>{tab}</Text>
          </TouchableOpacity>
        ))}
      </View>

      {/* Simple / Pro toggle */}
      <View style={styles.toggleWrap}>
        <ViewToggle mode={mode} onChange={setMode} />
      </View>

      {/* Tab content */}
      {activeTab === 'Overview'  && <OverviewTab  report={report} mode={mode} />}
      {activeTab === 'Valuation' && <ValuationTab report={report} mode={mode} />}
      {activeTab === 'Report'    && <ReportTab    report={report} mode={mode} />}
    </SafeAreaView>
  )
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.bgTertiary },
  stockHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: Spacing.xl,
    paddingVertical: Spacing.md,
    gap: Spacing.md,
  },
  backBtn: { padding: 4 },
  stockHeaderCenter: { flex: 1 },
  tickerRow: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  headerTicker: { fontSize: Typography.xl, fontWeight: Typography.medium, color: Colors.textPrimary },
  exchangeBadge: { paddingHorizontal: 6, paddingVertical: 2, borderRadius: 4, borderWidth: 0.5, borderColor: Colors.borderSecondary },
  exchangeText: { fontSize: Typography.xs, color: Colors.textTertiary },
  headerCompany: { fontSize: Typography.sm, color: Colors.textSecondary, marginTop: 2 },
  tabBar: {
    flexDirection: 'row',
    paddingHorizontal: Spacing.xl,
    gap: Spacing.xs,
    marginBottom: Spacing.xs,
  },
  tab: { paddingVertical: 8, paddingHorizontal: Spacing.md, borderRadius: Radius.full },
  tabActive: { backgroundColor: Colors.bgPrimary, borderWidth: 0.5, borderColor: Colors.borderSecondary },
  tabText: { fontSize: Typography.sm, color: Colors.textTertiary, fontWeight: Typography.medium },
  tabTextActive: { color: Colors.textPrimary },
  toggleWrap: { paddingHorizontal: Spacing.xl },
  tabContent: { padding: Spacing.xl, paddingTop: 0 },
  signalTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: Spacing.sm },
  signalLeft: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  signalArrow: { fontSize: 16, fontWeight: '500', color: Colors.greenDark },
  signalAgree: { fontSize: Typography.base, fontWeight: Typography.medium, color: Colors.greenDark },
  agreeBadge: { width: 32, height: 32, borderRadius: 16, backgroundColor: Colors.greenLight, alignItems: 'center', justifyContent: 'center' },
  agreeBadgeText: { fontSize: Typography.base, fontWeight: Typography.medium, color: Colors.greenText },
  signalHeadline: { fontSize: Typography.md, fontWeight: Typography.medium, color: Colors.textPrimary, marginBottom: 4 },
  signalWhy: { fontSize: Typography.sm, color: Colors.textSecondary, lineHeight: 18, marginBottom: Spacing.md },
  meterTrack: { height: 8, borderRadius: 4, backgroundColor: Colors.bgSecondary, position: 'relative', marginVertical: Spacing.sm },
  meterGradient: { position: 'absolute', left: 0, right: 0, top: 0, bottom: 0, borderRadius: 4, backgroundColor: Colors.bgSecondary },
  meterNeedle: { position: 'absolute', width: 14, height: 14, borderRadius: 7, backgroundColor: Colors.greenDark, borderWidth: 2.5, borderColor: Colors.bgPrimary, top: -3, marginLeft: -7 },
  meterLabels: { flexDirection: 'row', justifyContent: 'space-between' },
  meterLabel: { fontSize: Typography.xs, color: Colors.textTertiary },
  metricsGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginBottom: Spacing.sm },
  metricCard: { width: '47%', padding: Spacing.md, marginBottom: 0 },
  metricText: { fontSize: Typography.sm, color: Colors.textSecondary, lineHeight: 18 },
  catalystRow: { flexDirection: 'row', alignItems: 'flex-start', gap: 10, paddingVertical: 9, borderBottomWidth: 0.5, borderBottomColor: Colors.borderTertiary },
  catalystRowLast: { borderBottomWidth: 0 },
  catalystDot: { width: 6, height: 6, borderRadius: 3, marginTop: 5, flexShrink: 0 },
  catalystText: { fontSize: Typography.base, color: Colors.textPrimary, lineHeight: 18, flex: 1 },
  disclaimer: { fontSize: Typography.xs, color: Colors.textTertiary, textAlign: 'center', marginTop: Spacing.xl },
  proRatingRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start' },
  proRatingLabel: { fontSize: Typography.xs, color: Colors.textSecondary, marginBottom: 2 },
  proRating: { fontSize: Typography.xxl, fontWeight: Typography.medium, color: Colors.greenDark },
  proPriceTarget: { fontSize: Typography.xxl, fontWeight: Typography.medium, color: Colors.textPrimary },
  proUpside: { fontSize: Typography.sm, fontWeight: Typography.medium, marginTop: 2 },
  proLayerTitle: { fontSize: Typography.base, fontWeight: Typography.medium, color: Colors.textPrimary, marginBottom: 6 },
  proLayerBody: { fontSize: Typography.sm, color: Colors.textSecondary, lineHeight: 18 },
  tagRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 5, marginTop: Spacing.sm },
  tag: { paddingHorizontal: 8, paddingVertical: 2, borderRadius: 6 },
  tagText: { fontSize: Typography.xs, fontWeight: Typography.medium },
  dupontRow: { flexDirection: 'row', alignItems: 'center', gap: 3 },
  dupontBox: { flex: 1, backgroundColor: Colors.bgSecondary, borderRadius: Radius.sm, padding: 6, alignItems: 'center' },
  dupontBoxHighlight: { backgroundColor: Colors.tealLight, borderWidth: 0.5, borderColor: Colors.tealMid },
  dupontVal: { fontSize: Typography.base, fontWeight: Typography.medium, color: Colors.textPrimary },
  dupontLabel: { fontSize: 9, color: Colors.textTertiary, marginTop: 1 },
  dupontOp: { fontSize: Typography.sm, color: Colors.textTertiary },
  targetRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start' },
  targetLabel: { fontSize: Typography.sm, marginBottom: 2 },
  targetPrice: { fontSize: Typography.xxl, fontWeight: Typography.medium },
  targetUpside: { fontSize: Typography.xl, fontWeight: Typography.medium },
  totalReturn: { fontSize: Typography.sm, marginTop: 4 },
  methodCard: { backgroundColor: Colors.bgPrimary, borderRadius: Radius.lg, borderWidth: 0.5, borderColor: Colors.borderSecondary, padding: Spacing.lg, marginBottom: Spacing.sm },
  methodCardOpen: { borderColor: Colors.borderPrimary },
  methodTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start' },
  methodQuestion: { fontSize: Typography.base, fontWeight: Typography.medium, color: Colors.textPrimary, flex: 1, marginRight: Spacing.md, lineHeight: 18 },
  methodPrice: { fontSize: Typography.lg, fontWeight: Typography.medium, color: Colors.textPrimary },
  methodUp: { fontSize: Typography.xs, fontWeight: Typography.medium, color: Colors.greenText, textAlign: 'right', marginTop: 2 },
  methodSignal: { flexDirection: 'row', alignItems: 'center', gap: 5, marginTop: 8 },
  methodExpand: { marginTop: Spacing.md },
  techBadge: { backgroundColor: Colors.bgSecondary, borderRadius: 4, paddingHorizontal: 8, paddingVertical: 2, alignSelf: 'flex-start', marginBottom: 8 },
  techBadgeText: { fontSize: Typography.xs, fontWeight: Typography.medium, color: Colors.textSecondary },
  interpCard: { borderRadius: Radius.sm, padding: Spacing.md },
  interpText: { fontSize: Typography.xs, lineHeight: 17 },
  proMethodTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: Spacing.sm },
  proMethodName: { fontSize: Typography.base, fontWeight: Typography.medium, color: Colors.textPrimary },
  proMethodBasis: { fontSize: Typography.xs, color: Colors.textTertiary, marginTop: 2 },
  proMethodPrice: { fontSize: Typography.lg, fontWeight: Typography.medium, color: Colors.textPrimary },
  rangeTrack: { height: 5, backgroundColor: Colors.bgSecondary, borderRadius: 3, position: 'relative', marginVertical: 8 },
  rangeFill: { position: 'absolute', top: 0, bottom: 0, borderRadius: 3 },
  rangeDot: { position: 'absolute', width: 9, height: 9, borderRadius: 5, backgroundColor: Colors.textPrimary, borderWidth: 2, borderColor: Colors.bgPrimary, top: -2, marginLeft: -5 },
  rangeLabels: { flexDirection: 'row', justifyContent: 'space-between' },
  rangeLabel: { fontSize: 10, color: Colors.textTertiary },
  showAssumptionsBtn: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginTop: Spacing.md, paddingTop: Spacing.sm, borderTopWidth: 0.5, borderTopColor: Colors.borderTertiary },
  showAssumptionsText: { fontSize: Typography.sm, color: Colors.textSecondary },
  assumptionsPanel: { marginTop: Spacing.sm },
  assumptionRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 5, borderBottomWidth: 0.5, borderBottomColor: Colors.borderTertiary },
  assumptionKey: { fontSize: Typography.xs, color: Colors.textSecondary, flex: 1 },
  assumptionVal: { fontSize: Typography.xs, fontWeight: Typography.medium, color: Colors.textPrimary },
  tagBadge: { paddingHorizontal: 5, paddingVertical: 1, borderRadius: 5 },
  tagBadgeText: { fontSize: 9, fontWeight: Typography.medium },
  whyTitle: { fontSize: Typography.base, fontWeight: Typography.medium, color: Colors.textPrimary, marginBottom: 6 },
  whyBody: { fontSize: Typography.sm, color: Colors.textSecondary, lineHeight: 18, marginBottom: Spacing.sm },
  excludedRow: { flexDirection: 'row', gap: 6, paddingVertical: 5 },
  excludedX: { fontSize: Typography.sm, color: Colors.textTertiary },
  excludedText: { fontSize: Typography.xs, color: Colors.textTertiary, flex: 1, lineHeight: 16 },
  layerBlock: { marginBottom: Spacing.md },
  layerHeader: { flexDirection: 'row', alignItems: 'center', gap: 10, marginBottom: 8 },
  layerNum: { width: 24, height: 24, borderRadius: 12, alignItems: 'center', justifyContent: 'center' },
  layerNumText: { fontSize: Typography.xs, fontWeight: Typography.semibold },
  layerLabel: { fontSize: Typography.base, fontWeight: Typography.medium, color: Colors.textPrimary },
  layerBody: { fontSize: Typography.sm, color: Colors.textSecondary, lineHeight: 18, paddingLeft: 34 },
})
