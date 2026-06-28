import { Feather } from '@expo/vector-icons';
import { useLocalSearchParams, useRouter } from 'expo-router';
import React, { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Dimensions,
  FlatList,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { LineChart } from 'react-native-chart-kit';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useTheme } from '../theme';
import { useGetCompanyDetailsQuery } from '../../services/CompanydetailsApi';
import { useGetAnalystForecastQuery, useGetyahoofinanceCompanyDetailsQuery } from '../../services/YahooFinanceApi';
import AnalystForecast from './AnalystForecast';

// ─── Brisklens imports ────────────────────────────────────────────────────────
import { hasReport } from '../../services/brisklensService';
import StockDetailScreen   from './brisklens/StockDetailScreen';
import RequestReportScreen from './brisklens/RequestReportScreen';
import MarketHealthScreen  from './brisklens/MarketHealthScreen';

const screenWidth = Dimensions.get('window').width;
const TIME_RANGES = ['1D', '1W', '1M', '3M', '1Y', '5Y'];

// ─── Sub-components (unchanged) ───────────────────────────────────────────────

function KeyMetricCard({ label, value, color, colors }) {
  let valueColor = colors.text;
  if (color === 'positive') valueColor = colors.positive;
  if (color === 'negative') valueColor = colors.negative;
  return (
    <View style={styles.metricItem}>
      <Text style={[styles.metricLabel, { color: colors.subtext }]}>{label}</Text>
      <Text style={[styles.metricValue, { color: valueColor }]}>{value || 'N/A'}</Text>
    </View>
  );
}

function EarningsRow({ earnings, colors }) {
  const isBeat = earnings.status === 'Beat';
  const statusColor = isBeat ? colors.positive : colors.negative;
  return (
    <View style={[styles.earningsRow, { borderTopColor: colors.border }]}>
      <View style={styles.earningsQuarter}>
        <Text style={[styles.earningsQuarterText, { color: colors.text }]}>{earnings.quarter}</Text>
        <Text style={[styles.earningsDateText, { color: colors.subtext }]}>{earnings.date}</Text>
      </View>
      <View style={styles.earningsValues}>
        <Text style={[styles.earningsActualText, { color: colors.text }]}>EPS: {earnings.actual}</Text>
        <Text style={[styles.earningsEstText, { color: statusColor }]}>
          {earnings.status} (Est: {earnings.est})
        </Text>
      </View>
    </View>
  );
}

// ─── Brisklens modal views ────────────────────────────────────────────────────
// These slide up over CompanyDetails when the buttons are tapped.

function BrisklensModal({ visible, onClose, children, colors }) {
  if (!visible) return null;
  return (
    <View style={[StyleSheet.absoluteFill, { backgroundColor: colors.background, zIndex: 100 }]}>
      <SafeAreaView style={{ flex: 1 }}>
        {/* Close bar */}
        <TouchableOpacity
          onPress={onClose}
          style={[bStyles.closeBar, { borderBottomColor: colors.border, backgroundColor: colors.card }]}
        >
          <Feather name="chevron-down" size={20} color={colors.subtext} />
          <Text style={[bStyles.closeBarText, { color: colors.subtext }]}>Close</Text>
        </TouchableOpacity>
        {children}
      </SafeAreaView>
    </View>
  );
}

// ─── Main component ───────────────────────────────────────────────────────────

export default function CompanyDetails() {
  const { theme } = useTheme();
  const colors = theme.colors;
  const router = useRouter();
  const [activeRange, setActiveRange] = useState('1M');
  const { symbol } = useLocalSearchParams();

  // ─── Brisklens state ──────────────────────────────────────────────────────
  const [showAnalysis, setShowAnalysis]   = useState(false);
  const [showRequest, setShowRequest]     = useState(false);
  const [showMacro, setShowMacro]         = useState(false);
  const tickerHasReport = hasReport(symbol);

  // ─── Existing data fetching (unchanged) ───────────────────────────────────
  const {
    data: yahooData,
    isLoading: isYahooLoading,
    error: yahooError
  } = useGetyahoofinanceCompanyDetailsQuery({ symbol: symbol || 'AAPL', range: activeRange });

  const {
    data: alphaData,
  } = useGetCompanyDetailsQuery({ symbol: symbol || 'AAPL' });

  const forecastResults = useGetAnalystForecastQuery(symbol);

  const handleBack = () => router.back();

  if (isYahooLoading) {
    return (
      <SafeAreaView style={[styles.container, { backgroundColor: colors.background, justifyContent: 'center' }]}>
        <ActivityIndicator size="large" color={colors.primary} />
      </SafeAreaView>
    );
  }

  if (yahooError || !yahooData) {
    return (
      <SafeAreaView style={[styles.container, { backgroundColor: colors.background, justifyContent: 'center', alignItems: 'center' }]}>
        <Text style={{ color: colors.negative }}>Failed to load {symbol}</Text>
        <TouchableOpacity onPress={handleBack} style={{ marginTop: 20 }}>
          <Text style={{ color: colors.primary }}>Go Back</Text>
        </TouchableOpacity>
      </SafeAreaView>
    );
  }

  const { overview, price, chart } = yahooData;
  const isMarketClosed = activeRange === '1D' && (!chart.values || chart.values.length === 0);
  const earnings = alphaData?.earnings || [];

  // ─── Render header (unchanged except for button row) ──────────────────────
  const renderHeader = () => (
    <>
      {/* Price History & Chart Card */}
      <View style={[styles.card, styles.priceHistoryCard, { backgroundColor: colors.card, borderColor: colors.border }]}>
        <Text style={[styles.cardTitle, { color: colors.text }]}>Price</Text>
        {isMarketClosed && (
          <View style={styles.marketClosedBadge}>
            <Feather name="moon" size={12} color={colors.subtext} />
            <Text style={[styles.marketClosedText, { color: colors.subtext }]}>MARKET CLOSED</Text>
          </View>
        )}
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.rangeSelectorCard}>
          {TIME_RANGES.map((range) => (
            <TouchableOpacity
              key={range}
              style={[styles.rangeButtonBar, activeRange === range && { backgroundColor: colors.primary }]}
              onPress={() => setActiveRange(range)}
            >
              <Text style={[styles.rangeTextBar, { color: activeRange === range ? colors.card : colors.text }]}>
                {range}
              </Text>
            </TouchableOpacity>
          ))}
        </ScrollView>
        <LineChart
          data={{
            datasets: [{
              data: chart.values && chart.values.length > 0
                ? chart.values
                : [price.current || 0, price.current || 0, price.current || 0]
            }]
          }}
          width={screenWidth - 40}
          height={220}
          withDots={false}
          withInnerLines={false}
          withOuterLines={true}
          withVerticalLines={false}
          formatXLabel={(value) => {
            const totalPoints = chart?.labels?.length || 0;
            if (totalPoints === 0) return "";
            if (activeRange === '1W' || '5Y') return "";
            const index = chart.labels.indexOf(value);
            if (index === -1) return "";
            const interval = Math.floor(totalPoints / 3);
            if (index === 0) return value;
            if (interval > 0 && index % interval === 0 && index < totalPoints - (interval / 2)) return value;
            return "";
          }}
          chartConfig={{
            backgroundColor: colors.card,
            backgroundGradientFrom: colors.card,
            backgroundGradientTo: colors.card,
            decimalPlaces: 1,
            color: () => isMarketClosed ? colors.border : (price.isPositive ? colors.positive : colors.negative),
            labelColor: () => colors.subtext,
            propsForLabels: { fontSize: 11 },
            propsForBackgroundLines: { strokeDasharray: "2, 4", stroke: colors.border },
          }}
          bezier
          style={{ marginVertical: 16, borderRadius: 16, paddingRight: 60, marginLeft: -15 }}
        />
      </View>

      {/* Key Metrics */}
      <View style={[styles.card, styles.keyMetricsCard, { backgroundColor: colors.card, borderColor: colors.border }]}>
        <Text style={[styles.cardTitle, { color: colors.text }]}>Key Metrics</Text>
        <View style={styles.metricsGrid}>
          <KeyMetricCard label="Market Cap" value={`$${(overview.marketCap / 1e12).toFixed(2)}T`} colors={colors} />
          <KeyMetricCard label="P/E Ratio" value={overview.peRatio} colors={colors} />
          <KeyMetricCard label="Dividend" value={overview.dividendYield} colors={colors} />
          <KeyMetricCard label="52W High" value={`$${overview.high52}`} color="negative" colors={colors} />
          <KeyMetricCard label="52W Low" value={`$${overview.low52}`} color="positive" colors={colors} />
          <KeyMetricCard label="Avg Volume" value={overview.avgVolume} colors={colors} />
        </View>
      </View>

      {/* Analyst Forecast */}
      <AnalystForecast
        data={forecastResults.data}
        colors={colors}
        isLoading={forecastResults.isFetching}
      />

      {/* Historical Earnings */}
      <View style={[styles.card, styles.historicalEarningsCard, { backgroundColor: colors.card, borderColor: colors.border }]}>
        <Text style={[styles.cardTitle, { color: colors.text }]}>Historical Earnings</Text>
        {earnings.map((item, index) => (
          <EarningsRow key={index} earnings={item} colors={colors} />
        ))}
      </View>
    </>
  );

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: colors.background }]}>

      {/* ── HEADER ─────────────────────────────────────────────────────────── */}
      <View style={[styles.simpleHeader, { borderBottomColor: colors.border, backgroundColor: colors.card }]}>
        <TouchableOpacity onPress={handleBack} style={styles.iconWrapper}>
          <Feather name="arrow-left" size={24} color={colors.text} />
        </TouchableOpacity>

        <View style={styles.headerTitleContainer}>
          <Text style={[styles.simpleHeaderTitle, { color: colors.text }]}>{symbol}</Text>
          <Text style={[styles.headerTicker, { color: colors.subtext }]} numberOfLines={1}>
            {overview.name}
          </Text>
        </View>

        {/* ── BRISKLENS BUTTONS ──────────────────────────────────────────── */}
        <View style={bStyles.headerButtons}>

          {/* Macro button — always visible */}
          <TouchableOpacity
            style={[bStyles.macroBtn, { backgroundColor: colors.card, borderColor: colors.border }]}
            onPress={() => setShowMacro(true)}
          >
            <Feather name="activity" size={13} color={colors.subtext} />
            <Text style={[bStyles.macroBtnText, { color: colors.subtext }]}>Macro</Text>
          </TouchableOpacity>

          {/* Analysis or Request button */}
          {tickerHasReport ? (
            <TouchableOpacity
              style={[bStyles.analysisBtn, { backgroundColor: colors.primary }]}
              onPress={() => setShowAnalysis(true)}
            >
              <Feather name="bar-chart-2" size={13} color="#fff" />
              <Text style={bStyles.analysisBtnText}>Analysis</Text>
            </TouchableOpacity>
          ) : (
            <TouchableOpacity
              style={[bStyles.requestBtn, { backgroundColor: 'transparent', borderColor: colors.primary }]}
              onPress={() => setShowRequest(true)}
            >
              <Feather name="plus" size={13} color={colors.primary} />
              <Text style={[bStyles.requestBtnText, { color: colors.primary }]}>Request</Text>
            </TouchableOpacity>
          )}

        </View>
      </View>

      {/* ── PRICE DISPLAY ──────────────────────────────────────────────────── */}
      <View style={[styles.priceRangeBar, { backgroundColor: colors.card, borderBottomColor: colors.border }]}>
        <View>
          <Text style={[styles.currentPrice, { color: colors.text }]}>${price.current}</Text>
          <Text style={[styles.changeText, { color: price.isPositive ? colors.positive : colors.negative }]}>
            {price.change.toFixed(2)} ({price.changePercent.toFixed(2)}%)
          </Text>
        </View>
      </View>

      {/* ── MAIN LIST ──────────────────────────────────────────────────────── */}
      <FlatList
        data={[]}
        renderItem={() => null}
        ListHeaderComponent={renderHeader}
        ListFooterComponent={() => <View style={styles.buttonContainer} />}
        contentContainerStyle={styles.listContent}
      />

      {/* ── BRISKLENS MODALS ───────────────────────────────────────────────── */}

      {/* Full analysis report */}
      <BrisklensModal visible={showAnalysis} onClose={() => setShowAnalysis(false)} colors={colors}>
        <StockDetailScreen ticker={symbol} />
      </BrisklensModal>

      {/* Report request */}
      <BrisklensModal visible={showRequest} onClose={() => setShowRequest(false)} colors={colors}>
        <RequestReportScreen ticker={symbol} onClose={() => setShowRequest(false)} />
      </BrisklensModal>

      {/* Market health */}
      <BrisklensModal visible={showMacro} onClose={() => setShowMacro(false)} colors={colors}>
        <MarketHealthScreen />
      </BrisklensModal>

    </SafeAreaView>
  );
}

// ─── Brisklens button styles ──────────────────────────────────────────────────

const bStyles = StyleSheet.create({
  headerButtons: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    flexShrink: 0,
  },
  analysisBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 8,
  },
  analysisBtnText: {
    fontSize: 12,
    fontWeight: '600',
    color: '#fff',
  },
  requestBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 8,
    borderWidth: 1,
  },
  requestBtnText: {
    fontSize: 12,
    fontWeight: '600',
  },
  macroBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: 8,
    paddingVertical: 6,
    borderRadius: 8,
    borderWidth: 1,
  },
  macroBtnText: {
    fontSize: 12,
    fontWeight: '500',
  },
  closeBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    paddingVertical: 10,
    borderBottomWidth: 0.5,
  },
  closeBarText: {
    fontSize: 13,
    fontWeight: '500',
  },
})

// ─── Existing styles (unchanged) ─────────────────────────────────────────────

const styles = StyleSheet.create({
  container: { flex: 1 },
  card: { marginHorizontal: 16, borderRadius: 12, borderWidth: 1, padding: 15, marginBottom: 16 },
  cardTitle: { fontSize: 18, fontWeight: 'bold', marginBottom: 15 },
  simpleHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingHorizontal: 16, paddingVertical: 12, borderBottomWidth: 1 },
  headerTitleContainer: { flex: 1, flexDirection: 'row', alignItems: 'baseline', marginLeft: 10 },
  simpleHeaderTitle: { fontSize: 18, fontWeight: '700', marginRight: 5 },
  headerTicker: { fontSize: 14 },
  iconWrapper: { width: 30, height: 30, justifyContent: 'center', alignItems: 'center' },
  priceRangeBar: { paddingHorizontal: 16, paddingVertical: 10, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', borderBottomWidth: 1 },
  currentPrice: { fontSize: 32, fontWeight: 'bold' },
  changeText: { fontSize: 16, fontWeight: '600', marginTop: 2 },
  rangeSelectorCard: { flexDirection: 'row', alignItems: 'center', marginBottom: 10 },
  rangeButtonBar: { paddingHorizontal: 12, paddingVertical: 6, borderRadius: 8, marginRight: 8 },
  rangeTextBar: { fontWeight: '600', fontSize: 14 },
  listContent: { paddingBottom: 20, flexGrow: 1 },
  priceHistoryCard: { paddingBottom: 0, paddingTop: 10 },
  metricsGrid: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between' },
  metricItem: { width: '50%', marginBottom: 10, paddingRight: 15, paddingVertical: 5 },
  metricLabel: { fontSize: 14, marginBottom: 4 },
  metricValue: { fontSize: 16, fontWeight: 'bold' },
  earningsRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 12, borderTopWidth: 1 },
  earningsQuarter: { flexDirection: 'column' },
  earningsQuarterText: { fontSize: 16, fontWeight: 'bold' },
  earningsDateText: { fontSize: 12 },
  earningsValues: { alignItems: 'flex-end' },
  earningsActualText: { fontSize: 16, fontWeight: 'bold' },
  earningsEstText: { fontSize: 12 },
  buttonContainer: { flexDirection: 'row', paddingHorizontal: 16, marginTop: 10 },
  marketClosedBadge: { flexDirection: 'row', alignItems: 'center', backgroundColor: 'rgba(107, 114, 128, 0.1)', paddingHorizontal: 8, paddingVertical: 4, borderRadius: 4, gap: 4 },
  marketClosedText: { fontSize: 10, fontWeight: '700', letterSpacing: 0.5 },
  keyMetricsCard: {},
  historicalEarningsCard: {},
});
