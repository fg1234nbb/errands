import React, { useState, useEffect } from 'react'
import {
  View, Text, StyleSheet, ScrollView, TextInput,
  TouchableOpacity, SafeAreaView, KeyboardAvoidingView,
  Platform, Alert
} from 'react-native'
import { Ionicons } from '@expo/vector-icons'
import { submitReportRequest, fetchPopularRequests, getErrorMessage } from '../services/api'
import { Card, SectionLabel, LoadingState } from '../components/common'
import { Colors, Typography, Spacing, Radius } from '../constants/theme'

export default function RequestReportScreen({ navigation }) {
  const [ticker, setTicker]       = useState('')
  const [company, setCompany]     = useState('')
  const [note, setNote]           = useState('')
  const [email, setEmail]         = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [popular, setPopular]     = useState([])
  const [loadingPopular, setLoadingPopular] = useState(true)

  useEffect(() => {
    fetchPopularRequests()
      .then(data => setPopular(data.requests || []))
      .catch(() => {})
      .finally(() => setLoadingPopular(false))
  }, [])

  const handleSubmit = async () => {
    if (!ticker.trim()) {
      Alert.alert('Ticker required', 'Please enter a stock ticker symbol')
      return
    }
    setSubmitting(true)
    try {
      const result = await submitReportRequest({
        ticker:       ticker.trim(),
        company_name: company.trim() || undefined,
        user_note:    note.trim() || undefined,
        contact_email: email.trim() || undefined,
      })
      Alert.alert(
        'Request submitted',
        result.message,
        [{ text: 'OK', onPress: () => navigation.goBack() }]
      )
    } catch (err) {
      Alert.alert('Error', getErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <SafeAreaView style={styles.container}>
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        style={{ flex: 1 }}
      >
        <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">

          {/* Header */}
          <View style={styles.header}>
            <TouchableOpacity onPress={() => navigation.goBack()} style={styles.backBtn}>
              <Ionicons name="chevron-back" size={22} color={Colors.textPrimary} />
            </TouchableOpacity>
            <Text style={styles.headerTitle}>Request a report</Text>
            <View style={{ width: 30 }} />
          </View>

          <Text style={styles.subtitle}>
            Don't see a stock you're interested in? Request it — popular requests get prioritised.
          </Text>

          {/* Form */}
          <Card>
            <SectionLabel>Ticker symbol *</SectionLabel>
            <TextInput
              style={styles.input}
              placeholder="e.g. AAPL"
              placeholderTextColor={Colors.textTertiary}
              value={ticker}
              onChangeText={t => setTicker(t.toUpperCase())}
              autoCapitalize="characters"
              maxLength={10}
            />

            <SectionLabel style={{ marginTop: Spacing.md }}>Company name (optional)</SectionLabel>
            <TextInput
              style={styles.input}
              placeholder="e.g. Apple Inc."
              placeholderTextColor={Colors.textTertiary}
              value={company}
              onChangeText={setCompany}
            />

            <SectionLabel style={{ marginTop: Spacing.md }}>Why do you want this report? (optional)</SectionLabel>
            <TextInput
              style={[styles.input, styles.inputMultiline]}
              placeholder="e.g. Considering adding to my portfolio..."
              placeholderTextColor={Colors.textTertiary}
              value={note}
              onChangeText={setNote}
              multiline
              numberOfLines={3}
              maxLength={500}
            />

            <SectionLabel style={{ marginTop: Spacing.md }}>Email (optional — get notified when published)</SectionLabel>
            <TextInput
              style={styles.input}
              placeholder="your@email.com"
              placeholderTextColor={Colors.textTertiary}
              value={email}
              onChangeText={setEmail}
              keyboardType="email-address"
              autoCapitalize="none"
            />
          </Card>

          <TouchableOpacity
            style={[styles.submitBtn, submitting && styles.submitBtnDisabled]}
            onPress={handleSubmit}
            disabled={submitting}
          >
            <Text style={styles.submitBtnText}>
              {submitting ? 'Submitting...' : 'Submit request'}
            </Text>
          </TouchableOpacity>

          {/* Popular requests */}
          <SectionLabel style={{ marginTop: Spacing.xl }}>Most requested stocks</SectionLabel>
          {loadingPopular ? (
            <LoadingState />
          ) : popular.length === 0 ? (
            <Text style={styles.emptyText}>No requests yet — be the first!</Text>
          ) : (
            <Card>
              {popular.map((req, i) => (
                <View key={i} style={[styles.popularRow, i === popular.length - 1 && styles.popularRowLast]}>
                  <View>
                    <Text style={styles.popularTicker}>{req.ticker}</Text>
                    {req.company_name && (
                      <Text style={styles.popularCompany}>{req.company_name}</Text>
                    )}
                  </View>
                  <View style={styles.popularRight}>
                    <View style={[styles.statusChip, {
                      backgroundColor: req.status === 'in_progress' ? Colors.blueLight : Colors.bgSecondary
                    }]}>
                      <Text style={[styles.statusChipText, {
                        color: req.status === 'in_progress' ? Colors.blue : Colors.textTertiary
                      }]}>
                        {req.status === 'in_progress' ? 'In progress' : `${req.vote_count} vote${req.vote_count !== 1 ? 's' : ''}`}
                      </Text>
                    </View>
                    <TouchableOpacity
                      onPress={() => setTicker(req.ticker)}
                      style={styles.voteBtn}
                    >
                      <Text style={styles.voteBtnText}>+1</Text>
                    </TouchableOpacity>
                  </View>
                </View>
              ))}
            </Card>
          )}
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  )
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.bgTertiary },
  content: { padding: Spacing.xl, paddingBottom: Spacing.xxxl },
  header: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: Spacing.sm },
  backBtn: { padding: 4 },
  headerTitle: { fontSize: Typography.lg, fontWeight: Typography.medium, color: Colors.textPrimary },
  subtitle: { fontSize: Typography.sm, color: Colors.textSecondary, lineHeight: 18, marginBottom: Spacing.lg },
  input: {
    backgroundColor: Colors.bgSecondary,
    borderRadius: Radius.md,
    borderWidth: 0.5,
    borderColor: Colors.borderSecondary,
    paddingHorizontal: Spacing.md,
    paddingVertical: Spacing.sm,
    fontSize: Typography.base,
    color: Colors.textPrimary,
    marginBottom: 4,
  },
  inputMultiline: { minHeight: 70, textAlignVertical: 'top', paddingTop: Spacing.sm },
  submitBtn: {
    backgroundColor: Colors.blue,
    borderRadius: Radius.full,
    paddingVertical: Spacing.md,
    alignItems: 'center',
    marginTop: Spacing.md,
  },
  submitBtnDisabled: { opacity: 0.6 },
  submitBtnText: { fontSize: Typography.base, fontWeight: Typography.semibold, color: Colors.bgPrimary },
  emptyText: { fontSize: Typography.sm, color: Colors.textTertiary, textAlign: 'center', paddingVertical: Spacing.xl },
  popularRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: Spacing.sm, borderBottomWidth: 0.5, borderBottomColor: Colors.borderTertiary },
  popularRowLast: { borderBottomWidth: 0 },
  popularTicker: { fontSize: Typography.base, fontWeight: Typography.medium, color: Colors.textPrimary },
  popularCompany: { fontSize: Typography.xs, color: Colors.textTertiary, marginTop: 2 },
  popularRight: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  statusChip: { paddingHorizontal: 8, paddingVertical: 2, borderRadius: Radius.full },
  statusChipText: { fontSize: Typography.xs, fontWeight: Typography.medium },
  voteBtn: { backgroundColor: Colors.blueLight, paddingHorizontal: 10, paddingVertical: 4, borderRadius: Radius.full },
  voteBtnText: { fontSize: Typography.sm, fontWeight: Typography.semibold, color: Colors.blue },
})
