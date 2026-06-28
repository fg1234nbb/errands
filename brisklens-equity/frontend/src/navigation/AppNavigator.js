import React from 'react'
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs'
import { createStackNavigator } from '@react-navigation/stack'
import { Ionicons } from '@expo/vector-icons'
import { Colors, Typography } from '../constants/theme'

import WatchlistScreen      from '../screens/WatchlistScreen'
import StockDetailScreen    from '../screens/StockDetailScreen'
import MarketHealthScreen   from '../screens/MarketHealthScreen'
import RequestReportScreen  from '../screens/RequestReportScreen'

const Tab   = createBottomTabNavigator()
const Stack = createStackNavigator()

// ─── Stack for Stocks tab (list → detail → request) ─────────────────────────

const StocksStack = () => (
  <Stack.Navigator screenOptions={{ headerShown: false }}>
    <Stack.Screen name="Watchlist"     component={WatchlistScreen} />
    <Stack.Screen name="StockDetail"   component={StockDetailScreen} />
    <Stack.Screen name="RequestReport" component={RequestReportScreen} />
  </Stack.Navigator>
)

// ─── Tab navigator ────────────────────────────────────────────────────────────

const TABS = [
  { name: 'Stocks',  component: StocksStack,       icon: 'bar-chart',  label: 'Stocks'  },
  { name: 'Market',  component: MarketHealthScreen, icon: 'pulse',      label: 'Market'  },
  { name: 'Request', component: RequestReportScreen,icon: 'add-circle', label: 'Request' },
]

export default function AppNavigator() {
  return (
    <Tab.Navigator
      screenOptions={({ route }) => ({
        headerShown: false,
        tabBarStyle: {
          backgroundColor: Colors.bgPrimary,
          borderTopWidth: 0.5,
          borderTopColor: Colors.borderSecondary,
          paddingBottom: 8,
          paddingTop: 8,
          height: 60,
        },
        tabBarActiveTintColor:   Colors.navActive,
        tabBarInactiveTintColor: Colors.navInactive,
        tabBarLabelStyle: {
          fontSize: Typography.xs,
          fontWeight: Typography.medium,
          marginTop: 2,
        },
        tabBarIcon: ({ focused, color, size }) => {
          const tab = TABS.find(t => t.name === route.name)
          return (
            <Ionicons
              name={focused ? tab.icon : `${tab.icon}-outline`}
              size={22}
              color={color}
            />
          )
        },
      })}
    >
      {TABS.map(tab => (
        <Tab.Screen
          key={tab.name}
          name={tab.name}
          component={tab.component}
          options={{ tabBarLabel: tab.label }}
        />
      ))}
    </Tab.Navigator>
  )
}
