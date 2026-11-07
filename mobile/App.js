import { StatusBar } from 'expo-status-bar';
import { Button, StyleSheet, Text, View, ScrollView, TouchableOpacity, ActivityIndicator } from 'react-native';
import { useState } from 'react';

import ProductCard from './components/ProductCard';

const PC_IP = "192.168.1.71"
const PC_PORT = "8000"
// Set your API URL here. For local development, use your PC IP.
// When deployed to Google Cloud Run, replace this with your Cloud Run URL:
const API_BASE_URL = "https://grocery-flyer-analyzer-40589705487.europe-west1.run.app";
// const API_BASE_URL = "http://${PC_IP}:${PC_PORT}";

export default function App() {
  const [dealsCache, setDealsCache] = useState({
    rema1000: null,
    lidl: null,
    fotex: null,
  });
  const [activeStore, setActiveStore] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);
  
  // 1. Add our loading state
  const [isLoading, setIsLoading] = useState(false);

  const getRemaDeals = async () => {
    setIsLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/rema_deals`);

      if (!response.ok) {
        throw new Error(`Server returned ${response.status}: ${response.statusText}`);
      }

      const json = await response.json();
      setDealsCache(prev_object => ({ ...prev_object, rema1000: json.deals }));
      setErrorMsg(null);
    } catch (error) {
      console.error(error);
      setErrorMsg(error.message);
    } finally {
      setIsLoading(false); 
    }
  }

  const getLidlDeals = async () => {
    setIsLoading(true); // Start loading!
    try {
      const response = await fetch(`${API_BASE_URL}/lidl_deals`);

      if (!response.ok) {
        throw new Error(`Server returned ${response.status}: ${response.statusText}`);
      }

      const json = await response.json();
      setDealsCache(prev_object => ({ ...prev_object, lidl: json.deals }));
      setErrorMsg(null);
    } catch (error) {
      console.error(error);
      setErrorMsg(error.message);
    } finally {
      setIsLoading(false); // Stop loading regardless of success or failure
    }
  }

  const getFotexDeals = async () => {
    setIsLoading(true); 
    try {
      const response = await fetch(`${API_BASE_URL}/fotex_deals`);

      if (!response.ok) {
        throw new Error(`Server returned ${response.status}: ${response.statusText}`);
      }

      const json = await response.json();
      setDealsCache(prev_object => ({ ...prev_object, fotex: json.deals }));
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
      getRemaDeals();
    } else if (activeStore === "lidl") {
      getLidlDeals();
    } else if (activeStore === "fotex") {
      getFotexDeals();
    }
  };

  return (
    <View style={styles.container}>
      <ScrollView 
        style={styles.scrollBox}
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
      >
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

        {/* 4. Display the native loading spinner OR the output */}
        {isLoading ? (
          <ActivityIndicator size="large" color="#1a73e8" style={styles.spinner} />
        ) : (
          activeStore && dealsCache[activeStore]?.map((item, index) => (
            <ProductCard key={`${item.id}-${index}`} deal={item} />
          ))
        )} 
      </ScrollView>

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
    marginVertical: 15,
    width: '92%',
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
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: 20,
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
