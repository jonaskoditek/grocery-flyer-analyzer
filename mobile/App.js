import { StatusBar } from 'expo-status-bar';
import { Button, StyleSheet, Text, View, ScrollView, FlatList, TouchableOpacity, ActivityIndicator } from 'react-native';
import { useState } from 'react';

import ProductCard from './components/ProductCard';

const CLOUD_URL = process.env.EXPO_PUBLIC_CLOUD_API_URL;
const LOCAL_URL = process.env.EXPO_PUBLIC_LOCAL_API_URL;

const API_BASE_URL = __DEV__ ? LOCAL_URL : CLOUD_URL;

const MODES = [
  { id: "fitness", label: "💪 Fitness" },
  { id: "everyday", label: "🥦 Everyday" },
  { id: "treats", label: "🍕 Treats" },
];

export default function App() {
  const [dealsCache, setDealsCache] = useState({});
  const [activeStore, setActiveStore] = useState(null);
  const [activeMode, setActiveMode] = useState("fitness");
  const [errorMsg, setErrorMsg] = useState(null);
  const [isLoading, setIsLoading] = useState(false);

  const cacheKey = `${activeStore}_${activeMode}`;

  const getDeals = async (store) => {
    setIsLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/${store}_deals?mode=${activeMode}`);

      if (!response.ok) {
        throw new Error(`Server returned ${response.status}: ${response.statusText}`);
      }

      const json = await response.json();
      setDealsCache(prev_object => ({ ...prev_object, [cacheKey]: json.deals }));
      setErrorMsg(null);
    } catch (error) {
      console.error(error);
      setErrorMsg(error.message);
    } finally {
      setIsLoading(false);
    }
  }

  const performDealAnalysis = () => {
    if (activeStore === "rema1000") {
      getDeals("rema1000");
    } else if (activeStore === "lidl") {
      getDeals("lidl");
    } else if (activeStore === "fotex") {
      getDeals("fotex");
    }
  };

  const deals = activeStore && !isLoading ? (dealsCache[cacheKey] || []) : [];

  const listHeader = (
    <>
      <View style={styles.headerContainer}>
        <Text style={styles.title}>🛒 Grocery Flyer Analyzer</Text>

        <View style={styles.switchContainer}>
          <TouchableOpacity
            style={[styles.tab, activeStore === "rema1000" && styles.activeRemaTab]}
            onPress={() => setActiveStore("rema1000")}
          >
            <Text style={[styles.tabText, activeStore === "rema1000" && styles.activeText]}>
              🔴 Rema 1000
            </Text>
          </TouchableOpacity>

          <TouchableOpacity
            style={[styles.tab, activeStore === "lidl" && styles.activeLidlTab]}
            onPress={() => setActiveStore("lidl")}
          >
            <Text style={[styles.tabText, activeStore === "lidl" && styles.activeText]}>
              🟡 Lidl
            </Text>
          </TouchableOpacity>

          <TouchableOpacity
            style={[styles.tab, activeStore === "fotex" && styles.activeFotexTab]}
            onPress={() => setActiveStore("fotex")}
          >
            <Text style={[styles.tabText, activeStore === "fotex" && styles.activeText]}>
              🔵 Føtex
            </Text>
          </TouchableOpacity>
        </View>

        <Text style={styles.sectionLabel}>Item Focus</Text>

        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.modeScroll}
        >

          {MODES.map((mode) => (
            <TouchableOpacity
              key={mode.id}
              style={[styles.modePill, activeMode === mode.id && styles.activeModePill]}
              onPress={() => setActiveMode(mode.id)}
            >

            <Text style={[styles.modeText, activeMode === mode.id && styles.activeModeText]}>
              {mode.label}
            </Text>  
            </TouchableOpacity>
          ))}
        </ScrollView>

        <TouchableOpacity 
          style={[styles.scanButton, isLoading && styles.scanButtonDisabled]}
          onPress={performDealAnalysis}
          activeOpacity={0.8}
          disabled={isLoading || !activeStore}
        >
          <Text style={styles.scanButtonText}>
            {isLoading ? "Scanning..." : "Scan Deals"}
          </Text>
        </TouchableOpacity>
      </View>

      {/* Display Error if any */}
      {errorMsg && (
        <Text style={styles.errorMsg}>{errorMsg}</Text>
      )}

      {isLoading && (
        <ActivityIndicator size="large" color="#1a73e8" style={styles.spinner} />
      )}
    </>
  );

  return (
    <View style={styles.container}>
      <FlatList
        data={deals}
        keyExtractor={(item, index) => `${item.id}-${index}`}
        renderItem={({ item }) => <ProductCard deal={item} />}
        ListHeaderComponent={listHeader}
        style={styles.scrollBox}
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
        initialNumToRender={10}
        windowSize={5}
        removeClippedSubviews={true}
      />

      <StatusBar style="auto" />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f3f4f6',
    paddingTop: 60,
  },
  headerContainer: {
    alignItems: 'center',
    marginBottom: 20,
  },
  switchContainer: {
    flexDirection: 'row',
    backgroundColor: '#e5e7eb', // light gray
    borderRadius: 25,
    padding: 4,
    gap: 4,
    marginVertical: 15,
    width: '100%',
    maxWidth: 360,
  },
  title: {
    fontSize: 20,
    fontWeight: 'bold',
    marginBottom: 15,
    color: '#1a1a1a', 
  },
  tab: {
    flex: 1, 
    paddingVertical: 10,
    paddingHorizontal: 7,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: 20,
  },
  tabText: {
    color: '#4b5563',
    fontSize: 13,
    fontWeight: '600'
  },
  activeFotexTab: {
    backgroundColor: '#1d2f54', // Føtex Blue
  },
  activeLidlTab: {
    backgroundColor: '#0050aa', // Lidl Blue
  },
  activeRemaTab: {
    backgroundColor: '#e60000', // Rema Red
  },
  activeText: {
    color: '#ffffff', // White
  },
  tabText: {
    color: '#4b5563', // Gray
  },
  sectionLabel: {
    fontSize: 12,
    fontWeight: '600',
    color: '#6b7280',
    textTransform: 'uppercase',
    letterSpacing: 0.5,
    marginBottom: 8,
  },
  modeScroll: {
    flexDirection: 'row',
    gap: 8,
    paddingHorizontal: 10,
    marginBottom: 12,
  },
  modePill: {
    backgroundColor: '#e5e7eb', // Matches your switchContainer gray
    paddingVertical: 8,
    paddingHorizontal: 16,
    borderRadius: 20,           // Rounded pill shape
  },
  activeModePill: {
    backgroundColor: '#1a73e8', // Matches your Scan button blue when selected
  },
  modeText: {
    color: '#4b5563',
    fontSize: 14,
    fontWeight: '600',
  },
  activeModeText: {
    color: '#ffffff',
  },
  scanButton: {
    backgroundColor: '#1a73e8', // Google Blue
    paddingVertical: 12,
    paddingHorizontal: 32,
    borderRadius: 24, // Pill shape
    elevation: 2, 
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.15,
    shadowRadius: 4,
    marginTop: 10,
  },
  scanButtonDisabled: {
    backgroundColor: '#9ca3af', // Grey when disabled
    elevation: 0, // Remove shadow
  },
  scanButtonText: {
    color: '#ffffff',
    fontSize: 16,
    fontWeight: '600',
    letterSpacing: 0.25,
  },
  scrollBox: {
    width: '100%',
  },
  scrollContent: {
    paddingBottom: 60,
    paddingHorizontal: 14,
  },
  spinner: {
    marginTop: 40,
  },
  jsonText: {
    fontFamily: 'monospace',
    fontSize: 12,
    color: '#374151',
  },
  errorMsg: {
    color: 'red', 
    textAlign: 'center',
    marginTop: 10
  },
});
