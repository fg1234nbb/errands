import React, { useEffect, useState } from 'react'
import {
  View, Text, TextInput, TouchableOpacity, StyleSheet,
  ScrollView, Alert, ActivityIndicator, KeyboardAvoidingView, Platform
} from 'react-native'
import { useTheme } from '../../theme'
import { submitReportRequest, fetchPopularRequests } from '../../../services/brisklensService'

export default function RequestReportScreen({ ticker = '', onClose }) {
  const { theme } = useTheme()
  const C = theme.colors

  const [tickerInput, setTickerInput] = useState(ticker.toUpperCase())
  const [note, setNote]               = useState('')
  const [email, setEmail]             = useState('')
  const [submitting, setSubmitting]   = useState(false)
  const [popular, setPopular]         = useState([])
  const [loadingPop, setLoadingPop]   = useState(true)

  useEffect(() => {
    fetchPopularRequests()
      .then(d => setPopular(d.requests || []))
      .catch(() => {})
      .finally(() => setLoadingPop(false))
  }, [])

  const handleSubmit = async () => {
    if (!tickerInput.trim()) {
      Alert.alert('Required', 'Please enter a ticker symbol')
      return
    }
    setSubmitting(true)
    try {
      const result = await submitReportRequest({
        ticker: tickerInput.trim(),
        user_note: note.trim() || undefined,
        contact_email: email.trim() || undefined,
      })
      Alert.alert('Submitted', result.message, [
        { text: 'OK', onPress: onClose }
      ])
    } catch (err) {
      Alert.alert('Error', err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <KeyboardAvoidingView
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      style={{ flex: 1, backgroundColor: C.background }}
    >
      <ScrollView contentContainerStyle={[s.content]} keyboardShouldPersistTaps="handled">

        <Text style={[s.title, { color: C.text }]}>Request a report</Text>
        <Text style={[s.subtitle, { color: C.subtext }]}>
          Don't see a stock you want? Request it — popular requests get prioritised.
        </Text>

        <View style={[s.card, { backgroundColor: C.card, borderColor: C.border }]}>
          <Text style={[s.label, { color: C.subtext }]}>Ticker symbol *</Text>
          <TextInput
            style={[s.input, { backgroundColor: C.background, borderColor: C.border, color: C.text }]}
            placeholder="e.g. TSLA"
            placeholderTextColor={C.subtext}
            value={tickerInput}
            onChangeText={t => setTickerInput(t.toUpperCase())}
            autoCapitalize="characters"
            maxLength={10}
          />

          <Text style={[s.label, { color: C.subtext, marginTop: 14 }]}>Why do you want this? (optional)</Text>
          <TextInput
            style={[s.input, s.inputMulti, { backgroundColor: C.background, borderColor: C.border, color: C.text }]}
            placeholder="e.g. Considering adding to portfolio..."
            placeholderTextColor={C.subtext}
            value={note}
            onChangeText={setNote}
            multiline
            numberOfLines={3}
            maxLength={500}
          />

          <Text style={[s.label, { color: C.subtext, marginTop: 14 }]}>Email (optional — get notified when published)</Text>
          <TextInput
            style={[s.input, { backgroundColor: C.background, borderColor: C.border, color: C.text }]}
            placeholder="your@email.com"
            placeholderTextColor={C.subtext}
            value={email}
            onChangeText={setEmail}
            keyboardType="email-address"
            autoCapitalize="none"
          />
        </View>

        <TouchableOpacity
          style={[s.submitBtn, { backgroundColor: C.primary }, submitting && s.submitDisabled]}
          onPress={handleSubmit}
          disabled={submitting}
        >
          {submitting
            ? <ActivityIndicator color="#fff" />
            : <Text style={s.submitText}>Submit request</Text>
          }
        </TouchableOpacity>

        <Text style={[s.sectionLabel, { color: C.subtext }]}>MOST REQUESTED</Text>

        {loadingPop ? (
          <ActivityIndicator color={C.primary} style={{ marginTop: 16 }} />
        ) : (
          <View style={[s.card, { backgroundColor: C.card, borderColor: C.border }]}>
            {popular.map((req, i) => (
              <View key={i} style={[s.popularRow, { borderBottomColor: C.border }, i === popular.length - 1 && { borderBottomWidth: 0 }]}>
                <View>
                  <Text style={[s.popularTicker, { color: C.text }]}>{req.ticker}</Text>
                  {req.company_name && <Text style={[s.popularCompany, { color: C.subtext }]}>{req.company_name}</Text>}
                </View>
                <View style={s.popularRight}>
                  <View style={[s.statusChip, {
                    backgroundColor: req.status === 'in_progress' ? C.primary + '20' : C.background
                  }]}>
                    <Text style={[s.statusText, { color: req.status === 'in_progress' ? C.primary : C.subtext }]}>
                      {req.status === 'in_progress' ? 'In progress' : `${req.vote_count} vote${req.vote_count !== 1 ? 's' : ''}`}
                    </Text>
                  </View>
                  <TouchableOpacity
                    style={[s.voteBtn, { backgroundColor: C.primary + '20' }]}
                    onPress={() => setTickerInput(req.ticker)}
                  >
                    <Text style={[s.voteBtnText, { color: C.primary }]}>+1</Text>
                  </TouchableOpacity>
                </View>
              </View>
            ))}
          </View>
        )}
      </ScrollView>
    </KeyboardAvoidingView>
  )
}

const s = StyleSheet.create({
  content: { padding: 16, paddingBottom: 40 },
  title: { fontSize: 20, fontWeight: '600', marginBottom: 6 },
  subtitle: { fontSize: 13, lineHeight: 18, marginBottom: 20 },
  card: { borderRadius: 12, borderWidth: 0.5, padding: 14, marginBottom: 14 },
  label: { fontSize: 11, fontWeight: '600', letterSpacing: 0.4, marginBottom: 6, textTransform: 'uppercase' },
  input: { borderRadius: 8, borderWidth: 0.5, paddingHorizontal: 12, paddingVertical: 10, fontSize: 14 },
  inputMulti: { minHeight: 70, textAlignVertical: 'top', paddingTop: 10 },
  submitBtn: { borderRadius: 25, paddingVertical: 14, alignItems: 'center', marginBottom: 24 },
  submitDisabled: { opacity: 0.6 },
  submitText: { fontSize: 15, fontWeight: '600', color: '#fff' },
  sectionLabel: { fontSize: 11, fontWeight: '600', letterSpacing: 0.5, marginBottom: 10 },
  popularRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 10, borderBottomWidth: 0.5 },
  popularTicker: { fontSize: 14, fontWeight: '600' },
  popularCompany: { fontSize: 12, marginTop: 2 },
  popularRight: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  statusChip: { paddingHorizontal: 8, paddingVertical: 3, borderRadius: 20 },
  statusText: { fontSize: 11, fontWeight: '500' },
  voteBtn: { paddingHorizontal: 10, paddingVertical: 4, borderRadius: 20 },
  voteBtnText: { fontSize: 12, fontWeight: '700' },
})
