import React, { useState, useEffect } from 'react'
import {
  View, Text, StyleSheet, FlatList, TouchableOpacity,
  TextInput, SafeAreaView, RefreshControl
} from 'react-native'
import { Ionicons } from '@expo/vector-icons'
import { fetchStockList, getErrorMessage } from '../services/api'
import { Badge, LoadingState, ErrorState } from '../components/common'
import { Colors, Typography, Spacing, Radius } from '../constants/theme'

export default function WatchlistScreen({ navigation }) {
  const [stocks, setStocks]     = useState([])
  const [loading, setLoading]   = useState(true)
  const [error, setError]       = useState(null)
  const [search, setSearch]     = useState('')
  const [refreshing, setRefreshing] = useState(false)

  const load = async (silent = false) => {
    if (!silent) setLoading(true)
    setError(null)
    try {
      const data = await fetchStockList()
      setStocks(data.stocks)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }

  useEffect(() => { load() }, [])

  const filtered = stocks.filter(s =>
    s.ticker.includes(search.toUpperCase()) ||
    s.company_name?.toLowerCase().includes(search.toLowerCase())
  )

  const renderItem = ({ item }) => {
    const upside = item.price_at_report && item.price_target
      ? ((item.price_target / item.price_at_report - 1) * 100).toFixed(1)
      : null

    return (
      <TouchableOpacity
        style={styles.stockRow}
        onPress={() => navigation.navigate('StockDetail', { ticker: item.ticker })}
      >
        <View style={styles.stockLeft}>
          <View style={styles.tickerCircle}>
            <Text style={styles.tickerCircleText}>{item.ticker.slice(0, 2)}</Text>
          </View>
          <View>
            <Text style={styles.ticker}>{item.ticker}</Text>
            <Text style={styles.companyName} numberOfLines={1}>{item.company_name}</Text>
          </View>
        </View>
        <View style={styles.stockRight}>
          <Badge label={item.rating} />
          {upside && (
            <Text style={[
              styles.upside,
              { color: parseFloat(upside) >= 0 ? Colors.green : Colors.red }
            ]}>
              {parseFloat(upside) >= 0 ? '+' : ''}{upside}%
            </Text>
          )}
        </View>
      </TouchableOpacity>
    )
  }

  if (loading) return <LoadingState />
  if (error)   return <ErrorState message={error} onRetry={load} />

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Covered stocks</Text>
        <TouchableOpacity onPress={() => navigation.navigate('RequestReport')}>
          <Ionicons name="add-circle-outline" size={24} color={Colors.blue} />
        </TouchableOpacity>
      </View>

      <View style={styles.searchWrap}>
        <Ionicons name="search" size={16} color={Colors.textTertiary} style={styles.searchIcon} />
        <TextInput
          style={styles.searchInput}
          placeholder="Search ticker or company..."
          placeholderTextColor={Colors.textTertiary}
          value={search}
          onChangeText={setSearch}
          autoCapitalize="characters"
        />
        {search.length > 0 && (
          <TouchableOpacity onPress={() => setSearch('')}>
            <Ionicons name="close-circle" size={16} color={Colors.textTertiary} />
          </TouchableOpacity>
        )}
      </View>

      <FlatList
        data={filtered}
        keyExtractor={item => item.ticker}
        renderItem={renderItem}
        contentContainerStyle={styles.list}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => { setRefreshing(true); load(true) }}
            tintColor={Colors.blue}
          />
        }
        ListEmptyComponent={
          <View style={styles.empty}>
            <Text style={styles.emptyText}>
              {search ? `No results for "${search}"` : 'No stocks covered yet'}
            </Text>
            {!search && (
              <TouchableOpacity
                style={styles.requestBtn}
                onPress={() => navigation.navigate('RequestReport')}
              >
                <Text style={styles.requestBtnText}>Request a stock</Text>
              </TouchableOpacity>
            )}
          </View>
        }
      />
    </SafeAreaView>
  )
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.bgTertiary,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: Spacing.xl,
    paddingVertical: Spacing.lg,
  },
  headerTitle: {
    fontSize: Typography.xl,
    fontWeight: Typography.medium,
    color: Colors.textPrimary,
  },
  searchWrap: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.bgPrimary,
    marginHorizontal: Spacing.xl,
    marginBottom: Spacing.md,
    borderRadius: Radius.md,
    paddingHorizontal: Spacing.md,
    paddingVertical: Spacing.sm,
    borderWidth: 0.5,
    borderColor: Colors.borderSecondary,
    gap: Spacing.sm,
  },
  searchIcon: { flexShrink: 0 },
  searchInput: {
    flex: 1,
    fontSize: Typography.base,
    color: Colors.textPrimary,
  },
  list: {
    paddingHorizontal: Spacing.xl,
    paddingBottom: Spacing.xxxl,
  },
  stockRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: Colors.bgPrimary,
    borderRadius: Radius.lg,
    padding: Spacing.md,
    marginBottom: Spacing.sm,
    borderWidth: 0.5,
    borderColor: Colors.borderSecondary,
  },
  stockLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.md,
    flex: 1,
  },
  tickerCircle: {
    width: 38,
    height: 38,
    borderRadius: Radius.md,
    backgroundColor: Colors.blueLight,
    alignItems: 'center',
    justifyContent: 'center',
    flexShrink: 0,
  },
  tickerCircleText: {
    fontSize: Typography.sm,
    fontWeight: Typography.semibold,
    color: Colors.blue,
  },
  ticker: {
    fontSize: Typography.base,
    fontWeight: Typography.medium,
    color: Colors.textPrimary,
  },
  companyName: {
    fontSize: Typography.xs,
    color: Colors.textTertiary,
    marginTop: 2,
    maxWidth: 160,
  },
  stockRight: {
    alignItems: 'flex-end',
    gap: 4,
    flexShrink: 0,
  },
  upside: {
    fontSize: Typography.xs,
    fontWeight: Typography.medium,
  },
  empty: {
    alignItems: 'center',
    paddingTop: Spacing.xxxl,
    gap: Spacing.md,
  },
  emptyText: {
    fontSize: Typography.base,
    color: Colors.textTertiary,
  },
  requestBtn: {
    paddingHorizontal: Spacing.xl,
    paddingVertical: Spacing.sm,
    backgroundColor: Colors.blueLight,
    borderRadius: Radius.full,
  },
  requestBtnText: {
    fontSize: Typography.sm,
    fontWeight: Typography.medium,
    color: Colors.blue,
  },
})
