import { StatusBar } from 'expo-status-bar';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { StyleSheet, Text, View, FlatList, TouchableOpacity, ActivityIndicator } from 'react-native';
import { useState } from 'react';
import { Ionicons } from '@expo/vector-icons';

import ProductCard from './components/ProductCard';

const CLOUD_URL = process.env.EXPO_PUBLIC_CLOUD_API_URL;
const LOCAL_URL = process.env.EXPO_PUBLIC_LOCAL_API_URL;

const API_BASE_URL = __DEV__ ? LOCAL_URL : CLOUD_URL;

const STORES = [
  { id: "rema1000", label: "Rema 1000", activeStyle: "activeRemaTab" },
  { id: "lidl", label: "Lidl", activeStyle: "activeLidlTab" },
  { id: "fotex", label: "Føtex", activeStyle: "activeFotexTab" },
];

const MODES = [
  { id: "fitness", label: "Fitness", icon: "barbell-outline", color: "#16a34a" },
  { id: "everyday", label: "Everyday", icon: "basket", color: "#1a73e8"  },
  { id: "treats", label: "Treats", icon: "pizza-outline", color: "#db2777" },
];

export default function App() {
  const [dealsCache, setDealsCache] = useState({});
  const [activeStore, setActiveStore] = useState(null);
  const [activeMode, setActiveMode] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);
  const [isLoading, setIsLoading] = useState(false);

  const cacheKey = `${activeStore}_${activeMode}`;

  const getDeals = async (store, mode) => {
    setIsLoading(true);
    const key = `${store}_${mode}`;
    try {
      const response = await fetch(`${API_BASE_URL}/${store}_deals?mode=${mode}`);

      if (!response.ok) {
        throw new Error(`Server returned ${response.status}: ${response.statusText}`);
      }

      const json = await response.json();
      setDealsCache(prev_object => ({ ...prev_object, [key]: json.deals }));
      setErrorMsg(null);
    } catch (error) {
      console.error(error);
      setErrorMsg(error.message);
    } finally {
      setIsLoading(false);
    }
  };

  const performDealAnalysis = () => {
    if (activeStore && activeMode) {
      getDeals(activeStore, activeMode);
    }
  };

  const isScanDisabled = isLoading || !activeStore || !activeMode;
  const deals = activeStore && activeMode && !isLoading ? (dealsCache[cacheKey] || []) : [];

  const listHeader = (
    <View style={styles.headerContainer}>
      <View style={styles.brandRow}>
        <View style={styles.brandIconBadge}>
          <Ionicons name="cart-outline" size={18} color="#1a73e8" />
        </View>
        <Text style={styles.title}>
          Grocery Deal <Text style={styles.titleAccent}>Scanner</Text>
        </Text>
      </View>

      <View style={styles.switchContainer}>
        {STORES.map((store) => {
          const isActive = activeStore === store.id;
          return (
            <TouchableOpacity
              key={store.id}
              style={[styles.tab, isActive && styles[store.activeStyle]]}
              onPress={() => setActiveStore(store.id)}
              activeOpacity={0.8}
            >
              <Text style={[styles.tabText, isActive && styles.activeText]}>
                {store.label}
              </Text>
            </TouchableOpacity>
          );
        })}
      </View>

      <Text style={styles.sectionLabel}>Item Focus</Text>

      <View style={styles.modeRow}>
      {MODES.map((mode) => {
        const isActive = activeMode === mode.id;
        return (
          <TouchableOpacity
            key={mode.id}
            style={[
              styles.modePill,
              isActive && { backgroundColor: mode.color, shadowColor: mode.color, shadowOpacity: 0.3, shadowRadius: 6, elevation: 3 },
            ]}
            onPress={() => setActiveMode(mode.id)}
            activeOpacity={0.8}
          >
            <Ionicons
              name={isActive ? mode.icon : `${mode.icon}`}
              size={17}
              color={isActive ? '#ffffff' : mode.color}
            />
            <Text style={[styles.modeText, isActive && styles.activeModeText]}>
              {mode.label}
            </Text>
          </TouchableOpacity>
        );
      })}
      </View>

      <TouchableOpacity
        style={[styles.scanButton, isScanDisabled && styles.scanButtonDisabled]}
        onPress={performDealAnalysis}
        activeOpacity={0.85}
        disabled={isScanDisabled}
      >
        <Text style={styles.scanButtonText}>
          {isLoading ? "Scanning..." : "Scan Deals"}
        </Text>
      </TouchableOpacity>

      {errorMsg && (
        <Text style={styles.errorMsg}>{errorMsg}</Text>
      )}

      {isLoading && (
        <ActivityIndicator size="large" color="#1a73e8" style={styles.spinner} />
      )}
    </View>
  );

  let emptyTitle = "Ready to scan";
  let emptySubtitle = "Tap Scan Deals to pull this week's offers.";
  if (!activeStore && !activeMode) {
    emptyTitle = "Pick a store and item focus";
    emptySubtitle = "Choose Rema 1000, Lidl, or Føtex and an item focus above.";
  } else if (!activeStore) {
    emptyTitle = "Pick a store to start";
    emptySubtitle = "Choose Rema 1000, Lidl, or Føtex above.";
  } else if (!activeMode) {
    emptyTitle = "Pick an item focus";
    emptySubtitle = "Choose Fitness, Everyday, or Treats above.";
  }

  const emptyState = !isLoading && !errorMsg ? (
    <View style={styles.emptyCard}>
      <View style={styles.emptyIconCircle}>
        <Ionicons name="pricetag-outline" size={22} color="#1a73e8" />
      </View>
      <Text style={styles.emptyTitle}>
        {emptyTitle}
      </Text>
      <Text style={styles.emptySubtitle}>
        {emptySubtitle}
      </Text>
    </View>
  ) : null;

  return (
    <SafeAreaProvider>
      <SafeAreaView style={styles.container} edges={['top']}>

        <FlatList
          data={deals}
          keyExtractor={(item, index) => `${item.id}-${index}`}
          renderItem={({ item }) => <ProductCard deal={item} />}
          ListHeaderComponent={listHeader}
          ListEmptyComponent={emptyState}
          style={styles.scrollBox}
          contentContainerStyle={styles.scrollContainer}
          showsVerticalScrollIndicator={false}
          initialNumToRender={10}
          windowSize={5}
          removeClippedSubviews={true}
        />

        <StatusBar style="auto" />
      </SafeAreaView>
    </SafeAreaProvider>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f3f4f6',
  },
  headerContainer: {
    alignItems: 'center',
    marginBottom: 24,
  },
  brandRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    width: '100%',
    maxWidth: 360,
    marginBottom: 24,
  },
  brandIconBadge: {
    width: 34,
    height: 34,
    borderRadius: 11,
    backgroundColor: '#e8f0fe',
    alignItems: 'center',
    justifyContent: 'center',
  },
  title: {
    fontSize: 22,
    fontWeight: '700',
    color: '#111827',
    letterSpacing: -0.3,
  },
  titleAccent: {
    color: '#1a73e8',
  },
  sectionLabel: {
    fontSize: 12,
    fontWeight: '600',
    color: '#6b7280',
    textTransform: 'uppercase',
    letterSpacing: 0.5,
    marginBottom: 10,
  },
  switchContainer: {
    flexDirection: 'row',
    backgroundColor: '#e5e7eb',
    borderRadius: 28,
    padding: 5,
    gap: 4,
    marginBottom: 20,
    width: '100%',
    maxWidth: 360,
  },
  tab: {
    flex: 1,
    paddingVertical: 14,
    paddingHorizontal: 8,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: 22,
  },
  tabText: {
    color: '#4b5563',
    fontSize: 14,
    fontWeight: '600',
  },
  activeFotexTab: {
    backgroundColor: '#1d2f54',
  },
  activeLidlTab: {
    backgroundColor: '#0050aa',
  },
  activeRemaTab: {
    backgroundColor: '#e60000',
  },
  activeText: {
    color: '#ffffff',
    fontWeight: '700',
  },
  modeRow: {
    flexDirection: 'row',
    justifyContent: 'center',
    gap: 8,
    marginBottom: 26,
  },
  modePill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    backgroundColor: '#ffffff',
    paddingVertical: 10,
    paddingHorizontal: 16,
    borderRadius: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.05,
    shadowRadius: 3,
    elevation: 1,
  },
  activeModePill: {
    backgroundColor: '#1a73e8',
    shadowColor: '#1a73e8',
    shadowOpacity: 0.25,
    shadowRadius: 6,
    elevation: 3,
  },
  modeText: {
    color: '#4b5563',
    fontSize: 13,
    fontWeight: '600',
  },
  activeModeText: {
    color: '#ffffff',
  },
  scanButton: {
    backgroundColor: '#1a73e8',
    paddingVertical: 14,
    paddingHorizontal: 37,
    borderRadius: 24,
    shadowColor: '#1a73e8',
    shadowOffset: { width: 0, height: 3 },
    shadowOpacity: 0.25,
    shadowRadius: 6,
    elevation: 3,
  },
  scanButtonDisabled: {
    backgroundColor: '#9ca3af',
    shadowOpacity: 0,
    elevation: 0,
  },
  scanButtonText: {
    color: '#ffffff',
    fontSize: 15,
    fontWeight: '600',
    letterSpacing: 0.2,
  },
  emptyCard: {
    backgroundColor: '#ffffff',
    borderRadius: 16,
    paddingVertical: 28,
    paddingHorizontal: 20,
    alignItems: 'center',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.06,
    shadowRadius: 6,
    elevation: 2,
  },
  emptyIconCircle: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: '#e8f0fe',
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 12,
  },
  emptyTitle: {
    fontSize: 15,
    fontWeight: '700',
    color: '#1f2937',
    marginBottom: 4,
  },
  emptySubtitle: {
    fontSize: 13,
    color: '#6b7280',
    textAlign: 'center',
    lineHeight: 18,
  },
  scrollBox: {
    width: '100%',
  },
  scrollContainer: {
    paddingBottom: 60,
    paddingHorizontal: 14,
    paddingTop: 60,
  },
  spinner: {
    marginTop: 32,
  },
  errorMsg: {
    color: '#dc2626',
    textAlign: 'center',
    marginTop: 12,
    fontSize: 13,
  },
});
