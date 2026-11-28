import { useState } from 'react';
import { View, Text, Image, StyleSheet } from 'react-native';
import { Ionicons } from '@expo/vector-icons';

export default function ProductCard({ deal }) {
    const [imageFailed, setImageFailed] = useState(false);

    const savings = Number(deal.savings) || 0;
    const originalPrice = Number(deal.normal_price) || 0;
    const currentPrice = Number(deal.current_price) || 0;

    return (
        <View style={styles.card}>
            <View style={styles.imageContainer}>
                {deal.image_url && !imageFailed ? (
                    <Image
                        source={{ uri: deal.image_url }}
                        style={styles.image}
                        resizeMode="contain"
                        onError={() => setImageFailed(true)}
                    />
                ) : (
                    <Ionicons name="image-outline" size={28} color="#9ca3af" />
                )}

                {savings > 0 && (
                    <View style={styles.savingsBadge}>
                        <Text style={styles.savingsBadgeText}>Save {savings} DKK</Text>
                    </View>
                )}
            </View>

            <View style={styles.infoContainer}>
                <View>
                    <Text style={styles.name} numberOfLines={2}>
                        {deal.name}
                    </Text>
                    {deal.package_size ? (
                        <Text style={styles.packageSize}>{deal.package_size}</Text>
                    ) : null}
                </View>

                <View>
                    <View style={styles.priceRow}>
                        <Text style={styles.price}>
                            {deal.current_price}
                            <Text style={styles.currency}> DKK</Text>
                        </Text>
                        {originalPrice > currentPrice ? (
                            <Text style={styles.originalPrice}>{originalPrice} DKK</Text>
                        ) : null}
                    </View>
                    {deal.price_per_unit ? (
                        <Text style={styles.pricePerUnit}>{deal.price_per_unit}</Text>
                    ) : null}
                </View>
            </View>
        </View>
    );
}

const styles = StyleSheet.create({
    card: {
        width: '100%',
        flexDirection: 'row',
        backgroundColor: '#ffffff',
        borderRadius: 16,
        marginBottom: 12,
        padding: 12,
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 1 },
        shadowOpacity: 0.06,
        shadowRadius: 4,
        elevation: 2,
    },
    imageContainer: {
        width: 100,
        height: 100,
        backgroundColor: '#f8f9fa',
        borderRadius: 12,
        alignItems: 'center',
        justifyContent: 'center',
    },
    image: {
        width: '88%',
        height: '88%',
    },
    savingsBadge: {
        position: 'absolute',
        top: 5,
        left: 5,
        backgroundColor: '#e6f4ea',
        paddingVertical: 1,
        paddingHorizontal: 5,
        borderRadius: 6,
    },
    savingsBadgeText: {
        color: '#137333',
        fontWeight: '600',
        fontSize: 9,
    },
    infoContainer: {
        flex: 1,
        marginLeft: 14,
        justifyContent: 'space-between',
    },
    name: {
        fontSize: 14,
        fontWeight: '500',
        color: '#202124',
        lineHeight: 19,
    },
    packageSize: {
        fontSize: 12,
        color: '#5f6368',
        marginTop: 2,
    },
    priceRow: {
        flexDirection: 'row',
        alignItems: 'baseline',
        gap: 8,
    },
    price: {
        fontSize: 18,
        fontWeight: '600',
        color: '#202124',
    },
    currency: {
        fontSize: 12,
        fontWeight: '400',
        color: '#5f6368',
    },
    originalPrice: {
        fontSize: 12,
        color: '#80868b',
        textDecorationLine: 'line-through',
    },
    pricePerUnit: {
        fontSize: 12,
        color: '#5f6368',
        marginTop: 2,
    },
});
