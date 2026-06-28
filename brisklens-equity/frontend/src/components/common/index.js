import React from 'react'
import {
  View, Text, StyleSheet, TouchableOpacity,
  ActivityIndicator
} from 'react-native'
import { Colors, Typography, Spacing, Radius, getBadgeStyle } from '../../constants/theme'

// ─── Badge ────────────────────────────────────────────────────────────────────

export const Badge = ({ label, style }) => {
  const { bg, text } = getBadgeStyle(label)
  return (
    <View style={[styles.badge, { backgroundColor: bg }, style]}>
      <Text style={[styles.badgeText, { color: text }]}>{label}</Text>
    </View>
  )
}

// ─── Card ─────────────────────────────────────────────────────────────────────

export const Card = ({ children, style, highlight }) => (
  <View style={[
    styles.card,
    highlight && styles.cardHighlight,
    style
  ]}>
    {children}
  </View>
)

// ─── Section label ────────────────────────────────────────────────────────────

export const SectionLabel = ({ children, style }) => (
  <Text style={[styles.sectionLabel, style]}>{children}</Text>
)

// ─── Simple / Pro toggle ──────────────────────────────────────────────────────

export const ViewToggle = ({ mode, onChange }) => (
  <View style={styles.toggleWrap}>
    <TouchableOpacity
      style={[styles.toggleBtn, mode === 'simple' && styles.toggleBtnOn]}
      onPress={() => onChange('simple')}
    >
      <Text style={[styles.toggleText, mode === 'simple' && styles.toggleTextOn]}>
        Simple view
      </Text>
    </TouchableOpacity>
    <TouchableOpacity
      style={[styles.toggleBtn, mode === 'pro' && styles.toggleBtnOn]}
      onPress={() => onChange('pro')}
    >
      <Text style={[styles.toggleText, mode === 'pro' && styles.toggleTextOn]}>
        Professional
      </Text>
    </TouchableOpacity>
  </View>
)

// ─── Data row ─────────────────────────────────────────────────────────────────

export const DataRow = ({ label, value, last }) => (
  <View style={[styles.dataRow, last && styles.dataRowLast]}>
    <Text style={styles.dataKey}>{label}</Text>
    <Text style={styles.dataVal}>{value}</Text>
  </View>
)

// ─── Divider ──────────────────────────────────────────────────────────────────

export const Divider = ({ style }) => (
  <View style={[styles.divider, style]} />
)

// ─── Loading state ────────────────────────────────────────────────────────────

export const LoadingState = () => (
  <View style={styles.centreState}>
    <ActivityIndicator size="large" color={Colors.blue} />
    <Text style={styles.centreStateText}>Loading...</Text>
  </View>
)

// ─── Error state ──────────────────────────────────────────────────────────────

export const ErrorState = ({ message, onRetry }) => (
  <View style={styles.centreState}>
    <Text style={styles.errorText}>{message}</Text>
    {onRetry && (
      <TouchableOpacity style={styles.retryBtn} onPress={onRetry}>
        <Text style={styles.retryText}>Try again</Text>
      </TouchableOpacity>
    )}
  </View>
)

// ─── Meter bar (gradient track + needle) ─────────────────────────────────────

export const MeterBar = ({ pct = 50, reverse = false }) => {
  // pct 0-100, where needle sits
  const clamp = Math.max(2, Math.min(98, pct))
  return (
    <View style={styles.meterWrap}>
      <View style={styles.meterTrack}>
        <View style={[
          styles.meterNeedle,
          { left: `${clamp}%` }
        ]} />
      </View>
    </View>
  )
}

// ─── Styles ───────────────────────────────────────────────────────────────────

const styles = StyleSheet.create({
  badge: {
    paddingHorizontal: Spacing.sm,
    paddingVertical: 3,
    borderRadius: Radius.full,
    alignSelf: 'flex-start',
  },
  badgeText: {
    fontSize: Typography.xs,
    fontWeight: Typography.medium,
  },
  card: {
    backgroundColor: Colors.bgPrimary,
    borderRadius: Radius.lg,
    borderWidth: 0.5,
    borderColor: Colors.borderSecondary,
    padding: Spacing.lg,
    marginBottom: Spacing.sm,
  },
  cardHighlight: {
    borderColor: Colors.green,
    borderWidth: 1.5,
  },
  sectionLabel: {
    fontSize: Typography.xs,
    fontWeight: Typography.medium,
    color: Colors.textTertiary,
    letterSpacing: 0.5,
    textTransform: 'uppercase',
    marginBottom: Spacing.sm,
  },
  toggleWrap: {
    flexDirection: 'row',
    backgroundColor: Colors.bgSecondary,
    borderRadius: Radius.md,
    padding: 3,
    gap: 3,
    marginBottom: Spacing.lg,
  },
  toggleBtn: {
    flex: 1,
    paddingVertical: 7,
    borderRadius: 6,
    alignItems: 'center',
  },
  toggleBtnOn: {
    backgroundColor: Colors.bgPrimary,
    borderWidth: 0.5,
    borderColor: Colors.borderSecondary,
  },
  toggleText: {
    fontSize: Typography.sm,
    fontWeight: Typography.medium,
    color: Colors.textSecondary,
  },
  toggleTextOn: {
    color: Colors.textPrimary,
  },
  dataRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    paddingVertical: 5,
    borderBottomWidth: 0.5,
    borderBottomColor: Colors.borderTertiary,
  },
  dataRowLast: {
    borderBottomWidth: 0,
  },
  dataKey: {
    fontSize: Typography.sm,
    color: Colors.textSecondary,
    flex: 1,
    paddingRight: 8,
  },
  dataVal: {
    fontSize: Typography.sm,
    fontWeight: Typography.medium,
    color: Colors.textPrimary,
    textAlign: 'right',
    flexShrink: 0,
  },
  divider: {
    height: 0.5,
    backgroundColor: Colors.borderTertiary,
    marginVertical: Spacing.md,
  },
  centreState: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: Spacing.xxxl,
    gap: Spacing.md,
  },
  centreStateText: {
    fontSize: Typography.sm,
    color: Colors.textTertiary,
    marginTop: Spacing.sm,
  },
  errorText: {
    fontSize: Typography.base,
    color: Colors.textSecondary,
    textAlign: 'center',
    lineHeight: 20,
  },
  retryBtn: {
    marginTop: Spacing.sm,
    paddingHorizontal: Spacing.xl,
    paddingVertical: Spacing.sm,
    backgroundColor: Colors.blueLight,
    borderRadius: Radius.full,
  },
  retryText: {
    fontSize: Typography.sm,
    fontWeight: Typography.medium,
    color: Colors.blue,
  },
  meterWrap: {
    marginVertical: Spacing.sm,
  },
  meterTrack: {
    height: 8,
    borderRadius: 4,
    backgroundColor: Colors.bgSecondary,
    position: 'relative',
    overflow: 'visible',
  },
  meterNeedle: {
    position: 'absolute',
    width: 14,
    height: 14,
    borderRadius: 7,
    backgroundColor: Colors.green,
    borderWidth: 2.5,
    borderColor: Colors.bgPrimary,
    top: -3,
    marginLeft: -7,
  },
})
