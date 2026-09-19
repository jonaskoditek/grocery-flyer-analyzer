import { StatusBar } from 'expo-status-bar';
import { Button, StyleSheet, Text, View, ScrollView, TouchableOpacity } from 'react-native';
import { useState } from 'react';

import ProductCard from './components/ProductCard';

const PC_IP = "192.168.1.71"
const PC_PORT = "8000"

export default function App() {
  const [data, setData] = useState(null);
  const [activeStore, setActiveStore] = useState(null);

  const testHealth = async () => {
    try {
      const response = await fetch(`http://${PC_IP}:${PC_PORT}/health`);

      const json = await response.json();

      // save the data to state
      setData(json);
    } catch (error) {
        console.error(error);
        setData({ error: error.message });
    }
  }

  const getRemaDeals = async () => {
    try {
      const response = await fetch(`http://${PC_IP}:${PC_PORT}/rema_deals`);

      const json = await response.json();

      // save the data to state
      setData(json);
    } catch (error) {
      console.error(error);
      setData({ error: error.message });
    }
  }

    const getLidlDeals = async () => {
    try {
      const response = await fetch(`http://${PC_IP}:${PC_PORT}/lidl_deals`);

      const json = await response.json();

      // save the data to state
      setData(json);
    } catch (error) {
      console.error(error);
      setData({ error: error.message });
    }
  }

  const performDealAnalysis = () => {
    if (activeStore === "rema1000") {
      getRemaDeals();
    } else if (activeStore === "lidl") {
      getLidlDeals();
    }
  }

  return (
    <View style={styles.container}>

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

      </View>

      <Button
        title = "Scan Deals"
        onPress={performDealAnalysis}
      />

      {/* Display the output */}
      <ScrollView style={styles.scrollBox}>
        <Text style={styles.jsonText}>
          {data ? JSON.stringify(data, null, 2) : "No data yet. Tap the button to test health."}
        </Text>
      </ScrollView>

      <StatusBar style="auto" />
      </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#fff',
    alignItems: 'center',
    paddingTop: 60,
    paddingHorizontal: 20
  },
  switchContainer: {
    flexDirection: 'row',
    backgroundColor: '#e5e7eb', // light gray
    borderRadius: 25,
    padding: 4,
    marginVertical: 15,
    width: 250
  },
  title: {
    fontSize: 20,
    fontWeight: 'bold',
    marginBottom: 15,
    color: '#1a1a1a', 
  },
  tab: {
    width: '50%',  
    paddingVertical: 10,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: 20,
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
  scrollBox: {
    width: '100%',
    marginTop: 20,
    backgroundColor: '#f3f4f6', // light gray
    borderRadius: 10,
    padding: 12
  },
  jsonText: {
    fontFamily: 'monospace',
    fontSize: 12,
    color: '#374151',
  }
});
