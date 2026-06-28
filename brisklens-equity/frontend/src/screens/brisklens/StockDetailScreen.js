// Brisklens StockDetailScreen — modal-compatible version
// Accepts `ticker` as a prop instead of navigation param

import React, { useEffect, useState } from 'react'
import {
  View, Text, StyleSheet, ScrollView, TouchableOpacity, ActivityIndicator
} from 'react-native'
import { fetchStockReport } from '../../../services/brisklensService'

// Reuse theme colours from your existing app
import { useTheme } from '../../theme'

const TABS = ['Overview', 'Valuation', 'Report']

export default function StockDetailScreen({ ticker }) {
  const { theme } = useTheme()
  const C = theme.colors

  const [report, setReport]   = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState(null)
  const [tab, setTab]         = useState('Overview')
  const [mode, setMode]       = useState('simple')

  useEffect(() => {
    setLoading(true)
    fetchStockReport(ticker)
      .then(setReport)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [ticker])

  if (loading) return (
    <View style={[s.centre, { backgroundColor: C.background }]}>
      <ActivityIndicator color={C.primary} size="large" />
    </View>
  )

  if (error || !report) return (
    <View style={[s.centre, { backgroundColor: C.background }]}>
      <Text style={{ color: C.negative }}>{error || 'No report found'}</Text>
    </View>
  )

  const upside = ((report.price_target / report.price_at_report - 1) * 100).toFixed(1)

  return (
    <View style={[s.container, { backgroundColor: C.background }]}>

      {/* Ticker + rating row */}
      <View style={[s.topRow, { backgroundColor: C.card, borderBottomColor: C.border }]}>
        <View>
          <Text style={[s.ticker, { color: C.text }]}>{report.ticker}</Text>
          <Text style={[s.company, { color: C.subtext }]}>{report.company_name}</Text>
        </View>
        <View style={[s.ratingPill, { backgroundColor: C.primary }]}>
          <Text style={s.ratingText}>{report.rating}</Text>
        </View>
      </View>

      {/* Simple / Pro toggle */}
      <View style={[s.toggleWrap, { backgroundColor: C.card }]}>
        {['simple', 'pro'].map(m => (
          <TouchableOpacity
            key={m}
            style={[s.toggleBtn, mode === m && { backgroundColor: C.background, borderColor: C.border, borderWidth: 0.5 }]}
            onPress={() => setMode(m)}
          >
            <Text style={[s.toggleText, { color: mode === m ? C.text : C.subtext }]}>
              {m === 'simple' ? 'Simple view' : 'Professional'}
            </Text>
          </TouchableOpacity>
        ))}
      </View>

      {/* Tab bar */}
      <View style={[s.tabBar, { backgroundColor: C.card, borderBottomColor: C.border }]}>
        {TABS.map(t => (
          <TouchableOpacity
            key={t}
            style={[s.tab, tab === t && { borderBottomColor: C.primary, borderBottomWidth: 2 }]}
            onPress={() => setTab(t)}
          >
            <Text style={[s.tabText, { color: tab === t ? C.primary : C.subtext }]}>{t}</Text>
          </TouchableOpacity>
        ))}
      </View>

      <ScrollView contentContainerStyle={s.scroll}>

        {/* ── OVERVIEW ─────────────────────────────────────────────────── */}
        {tab === 'Overview' && (
          <>
            {/* Signal card */}
            <View style={[s.card, s.signalCard, { backgroundColor: C.card, borderColor: C.primary }]}>
              <View style={s.signalTop}>
                <Text style={[s.signalAgree, { color: C.positive }]}>↑ All signals agree</Text>
                <View style={[s.agreeBadge, { backgroundColor: C.positive + '20' }]}>
                  <Text style={[s.agreeBadgeText, { color: C.positive }]}>{report.signal_count}</Text>
                </View>
              </View>
              <Text style={[s.headline, { color: C.text }]}>{report.simple_headline}</Text>
              <Text style={[s.subtext, { color: C.subtext }]}>{report.simple_why}</Text>

              {/* Meter bar */}
              <View style={[s.meterTrack, { backgroundColor: C.border }]}>
                <View style={s.meterGradient} />
                <View style={[s.meterNeedle, { left: '72%', backgroundColor: C.positive }]} />
              </View>
              <View style={s.meterLabels}>
                {['Overvalued', 'Fair value', 'Undervalued'].map(l => (
                  <Text key={l} style={[s.meterLabel, { color: C.subtext }]}>{l}</Text>
                ))}
              </View>
            </View>

            {mode === 'simple' ? (
              <>
                <Text style={[s.sectionLabel, { color: C.subtext }]}>WHAT YOU'RE GETTING</Text>
                {(report.simple_getting || []).map((item, i) => (
                  <View key={i} style={[s.bulletRow, { borderBottomColor: C.border }]}>
                    <Text style={[s.bulletDot, { color: C.positive }]}>•</Text>
                    <Text style={[s.bulletText, { color: C.text }]}>{item}</Text>
                  </View>
                ))}
                <Text style={[s.sectionLabel, { color: C.subtext, marginTop: 16 }]}>THINGS TO WATCH</Text>
                {(report.simple_watch || []).map((item, i) => (
                  <View key={i} style={[s.bulletRow, { borderBottomColor: C.border }]}>
                    <Text style={[s.bulletDot, { color: i === report.simple_watch.length - 1 ? C.warning || '#EF9F27' : C.positive }]}>•</Text>
                    <Text style={[s.bulletText, { color: C.text }]}>{item}</Text>
                  </View>
                ))}
              </>
            ) : (
              <>
                {/* Pro: price target + DuPont */}
                <View style={[s.card, { backgroundColor: C.card, borderColor: C.border }]}>
                  <View style={s.proTargetRow}>
                    <View>
                      <Text style={[s.proLabel, { color: C.subtext }]}>Price target</Text>
                      <Text style={[s.proTarget, { color: C.text }]}>${report.price_target}</Text>
                    </View>
                    <View style={{ alignItems: 'flex-end' }}>
                      <Text style={[s.proLabel, { color: C.subtext }]}>Upside</Text>
                      <Text style={[s.proUpside, { color: C.positive }]}>+{upside}%</Text>
                    </View>
                  </View>
                </View>
                {report.layer2?.dupont && (
                  <View style={[s.card, { backgroundColor: C.card, borderColor: C.border }]}>
                    <Text style={[s.cardTitle, { color: C.text }]}>DuPont</Text>
                    <View style={s.dupontRow}>
                      {[
                        { k: 'Op. margin', v: `${report.layer2.dupont.op_margin}%` },
                        { k: 'Asset turn.', v: `${report.layer2.dupont.asset_turnover}×` },
                        { k: 'Leverage', v: `${report.layer2.dupont.leverage}×` },
                        { k: 'RoE', v: `${report.layer2.dupont.roe}%`, hi: true },
                      ].map((item, i) => (
                        <React.Fragment key={i}>
                          {i > 0 && <Text style={{ color: C.subtext }}>×</Text>}
                          <View style={[s.dupontBox, { backgroundColor: item.hi ? C.positive + '20' : C.background }]}>
                            <Text style={[s.dupontVal, { color: item.hi ? C.positive : C.text }]}>{item.v}</Text>
                            <Text style={[s.dupontKey, { color: C.subtext }]}>{item.k}</Text>
                          </View>
                        </React.Fragment>
                      ))}
                    </View>
                  </View>
                )}
              </>
            )}

            {/* Exit conditions — both modes */}
            <Text style={[s.sectionLabel, { color: C.subtext, marginTop: 16 }]}>EXIT IF</Text>
            <View style={[s.card, { backgroundColor: '#FAEEDA', borderColor: '#FAC775' }]}>
              {(report.simple_exit || report.layer5?.exit_if || []).map((item, i) => (
                <View key={i} style={[s.bulletRow, { borderBottomColor: '#FAC775' }]}>
                  <Text style={{ color: '#E24B4A', marginRight: 6 }}>•</Text>
                  <Text style={{ fontSize: 13, color: '#633806', flex: 1, lineHeight: 18 }}>{item}</Text>
                </View>
              ))}
            </View>
          </>
        )}

        {/* ── VALUATION ────────────────────────────────────────────────── */}
        {tab === 'Valuation' && (
          <>
            <View style={[s.card, { backgroundColor: '#EAF3DE', borderColor: '#97C459' }]}>
              <View style={s.proTargetRow}>
                <View>
                  <Text style={[s.proLabel, { color: '#3B6D11' }]}>Blended target</Text>
                  <Text style={[s.proTarget, { color: '#0F6E56' }]}>${report.layer4?.blended_target}</Text>
                </View>
                <View style={{ alignItems: 'flex-end' }}>
                  <Text style={[s.proLabel, { color: '#3B6D11' }]}>Upside</Text>
                  <Text style={[s.proUpside, { color: '#0F6E56' }]}>+{upside}%</Text>
                </View>
              </View>
              <Text style={{ fontSize: 12, color: '#3B6D11', marginTop: 6 }}>{report.layer4?.total_return}</Text>
            </View>

            {(report.layer4?.methods || []).map((m, i) => (
              <View key={i} style={[s.card, { backgroundColor: C.card, borderColor: C.border }]}>
                <View style={s.proTargetRow}>
                  <Text style={[s.methodQ, { color: C.text, flex: 1, marginRight: 12 }]}>
                    {mode === 'simple' ? m.plain_label : m.technical_name}
                  </Text>
                  <View style={{ alignItems: 'flex-end' }}>
                    <Text style={[s.proTarget, { color: C.text }]}>${m.base}</Text>
                    <Text style={[{ fontSize: 11, color: C.positive, fontWeight: '600' }]}>
                      +{((m.base / report.price_at_report - 1) * 100).toFixed(1)}%
                    </Text>
                  </View>
                </View>
                <View style={s.bearBaseBull}>
                  <Text style={[s.rangeLabel, { color: C.negative }]}>Bear ${m.bear}</Text>
                  <Text style={[s.rangeLabel, { color: C.subtext }]}>Base ${m.base}</Text>
                  <Text style={[s.rangeLabel, { color: C.positive }]}>Bull ${m.bull}</Text>
                </View>
                {mode === 'pro' && (
                  <Text style={[{ fontSize: 11, color: C.subtext, marginTop: 6 }]}>{m.key_assumption}</Text>
                )}
              </View>
            ))}

            {/* Why these models */}
            <View style={[s.card, { backgroundColor: C.card, borderColor: C.border }]}>
              <Text style={[s.cardTitle, { color: C.text }]}>Why these models?</Text>
              <Text style={[s.subtext, { color: C.subtext, marginBottom: 10 }]}>{report.methodology?.summary}</Text>
              {(report.methodology?.excluded || []).map((ex, i) => (
                <View key={i} style={[s.bulletRow, { borderBottomColor: C.border }]}>
                  <Text style={{ color: C.subtext, marginRight: 6, textDecorationLine: 'line-through', fontSize: 12 }}>{ex.method}</Text>
                  <Text style={{ fontSize: 11, color: C.subtext, flex: 1 }}>{ex.reason}</Text>
                </View>
              ))}
            </View>
          </>
        )}

        {/* ── REPORT ───────────────────────────────────────────────────── */}
        {tab === 'Report' && (
          <>
            {[
              { num: '1', label: 'Business & industry', content: report.layer1?.body, tags_green: report.layer1?.tags_green, tags_amber: report.layer1?.tags_amber },
              { num: '2', label: 'Historical financials', content: report.layer2?.red_flags?.join(' · ') },
              { num: '3', label: 'Forecasting', content: report.layer3?.key_assumption },
              { num: '4', label: 'Valuation', content: report.layer4?.convergence },
              { num: '5', label: 'Investment decision', content: report.layer5?.rationale },
            ].map((layer, i) => (
              <View key={i} style={[s.card, { backgroundColor: C.card, borderColor: C.border }]}>
                <View style={s.layerHeader}>
                  <View style={[s.layerNum, { backgroundColor: C.primary + '20' }]}>
                    <Text style={[s.layerNumText, { color: C.primary }]}>{layer.num}</Text>
                  </View>
                  <Text style={[s.cardTitle, { color: C.text, marginBottom: 0, fontSize: 14 }]}>{layer.label}</Text>
                </View>
                <Text style={[s.subtext, { color: C.subtext, marginTop: 8 }]}>{layer.content}</Text>
                {layer.tags_green && (
                  <View style={s.tagRow}>
                    {layer.tags_green.map((t, j) => (
                      <View key={j} style={[s.tag, { backgroundColor: '#EAF3DE' }]}>
                        <Text style={[s.tagText, { color: '#27500A' }]}>{t}</Text>
                      </View>
                    ))}
                    {(layer.tags_amber || []).map((t, j) => (
                      <View key={j} style={[s.tag, { backgroundColor: '#FAEEDA' }]}>
                        <Text style={[s.tagText, { color: '#633806' }]}>{t}</Text>
                      </View>
                    ))}
                  </View>
                )}
              </View>
            ))}

            <Text style={[s.disclaimer, { color: C.subtext }]}>For informational purposes only · Not financial advice</Text>
          </>
        )}

      </ScrollView>
    </View>
  )
}

const s = StyleSheet.create({
  container: { flex: 1 },
  centre: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  topRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingHorizontal: 16, paddingVertical: 12, borderBottomWidth: 0.5 },
  ticker: { fontSize: 18, fontWeight: '700' },
  company: { fontSize: 13, marginTop: 2 },
  ratingPill: { paddingHorizontal: 12, paddingVertical: 5, borderRadius: 20 },
  ratingText: { fontSize: 12, fontWeight: '600', color: '#fff' },
  toggleWrap: { flexDirection: 'row', padding: 3, gap: 3, margin: 12, borderRadius: 8 },
  toggleBtn: { flex: 1, paddingVertical: 7, borderRadius: 6, alignItems: 'center' },
  toggleText: { fontSize: 12, fontWeight: '500' },
  tabBar: { flexDirection: 'row', borderBottomWidth: 0.5, paddingHorizontal: 16 },
  tab: { paddingVertical: 10, paddingHorizontal: 16 },
  tabText: { fontSize: 13, fontWeight: '500' },
  scroll: { padding: 16, paddingBottom: 40 },
  card: { borderRadius: 12, borderWidth: 0.5, padding: 14, marginBottom: 12 },
  signalCard: { borderWidth: 1.5 },
  signalTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 },
  signalAgree: { fontSize: 13, fontWeight: '600' },
  agreeBadge: { width: 32, height: 32, borderRadius: 16, alignItems: 'center', justifyContent: 'center' },
  agreeBadgeText: { fontSize: 12, fontWeight: '600' },
  headline: { fontSize: 15, fontWeight: '500', marginBottom: 4 },
  subtext: { fontSize: 12, lineHeight: 18 },
  meterTrack: { height: 8, borderRadius: 4, marginVertical: 12, position: 'relative' },
  meterGradient: { position: 'absolute', left: 0, right: 0, top: 0, bottom: 0, borderRadius: 4 },
  meterNeedle: { position: 'absolute', width: 14, height: 14, borderRadius: 7, borderWidth: 2.5, borderColor: '#fff', top: -3, marginLeft: -7 },
  meterLabels: { flexDirection: 'row', justifyContent: 'space-between' },
  meterLabel: { fontSize: 10 },
  sectionLabel: { fontSize: 11, fontWeight: '600', letterSpacing: 0.5, marginBottom: 8, marginTop: 4 },
  bulletRow: { flexDirection: 'row', alignItems: 'flex-start', paddingVertical: 8, borderBottomWidth: 0.5 },
  bulletDot: { marginRight: 8, fontSize: 16, marginTop: -2 },
  bulletText: { fontSize: 13, flex: 1, lineHeight: 18 },
  cardTitle: { fontSize: 15, fontWeight: '600', marginBottom: 10 },
  proTargetRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start' },
  proLabel: { fontSize: 11, marginBottom: 2 },
  proTarget: { fontSize: 22, fontWeight: '500' },
  proUpside: { fontSize: 16, fontWeight: '500' },
  dupontRow: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  dupontBox: { flex: 1, borderRadius: 6, padding: 6, alignItems: 'center' },
  dupontVal: { fontSize: 13, fontWeight: '600' },
  dupontKey: { fontSize: 9, marginTop: 1 },
  methodQ: { fontSize: 13, fontWeight: '500', lineHeight: 18 },
  bearBaseBull: { flexDirection: 'row', justifyContent: 'space-between', marginTop: 8 },
  rangeLabel: { fontSize: 11, fontWeight: '500' },
  layerHeader: { flexDirection: 'row', alignItems: 'center', gap: 10, marginBottom: 2 },
  layerNum: { width: 24, height: 24, borderRadius: 12, alignItems: 'center', justifyContent: 'center' },
  layerNumText: { fontSize: 11, fontWeight: '600' },
  tagRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 5, marginTop: 10 },
  tag: { paddingHorizontal: 8, paddingVertical: 2, borderRadius: 6 },
  tagText: { fontSize: 11, fontWeight: '500' },
  disclaimer: { fontSize: 11, textAlign: 'center', marginTop: 16, marginBottom: 8 },
})
