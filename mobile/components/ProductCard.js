import { View, Text, Image, StyleSheet } from 'react-native';

export default function ProductCard({ deal }) {
    const savings = Number(deal.savings) || 0;
    const originalPrice = Number(deal.normal_price) || 0;
    const pricePerUnit = deal.price_per_unit;

    return (
        <View style={styles.card}> 

            <View style={styles.imageContainer}>
                <Image 
                source={{ uri: deal.image_url}}
                style={styles.image}
                resizeMode="contain"
                />

            {/* Floating Savings Tag (if available) */}
            {savings > 0 && (
                <View style={styles.savings}>
                    <Text style={styles.savingsText}>Save {savings} DKK</Text>
                </View>
            )}
            </View>

            {/* PRODUCT DETAILS */}
            <View style={styles.infoContainer}>
                <View>
                    <Text style={styles.name} numberOfLines={2}>
                        {deal.name}
                    </Text>
                    {deal.package_size ? (
                        <Text style={styles.package_size}>{deal.package_size}</Text>
                    ) : null}
                </View>
                
                {/* Price section */}
                <View style={styles.priceSection}>
                    <View style={styles.priceRow}>
                        <Text style={styles.price}>{deal.current_price} DKK</Text>

                        {/* Show original price if available */}
                        {originalPrice > 0 ? (
                            <Text style={styles.originalPrice}>{originalPrice} DKK</Text>
                        ) : null}
                    </View>

                    {/* Unit price directly underneath */}
                    {pricePerUnit ? (
                        <Text style={styles.pricePerUnit}>{pricePerUnit}</Text>
                    ) : null}
                </View>
            </View>
        </View>
    )
}

const styles = StyleSheet.create({
    card: {
        width: '100%',
        flexDirection: 'row', 
        backgroundColor: '#ffffff',
        borderRadius: 16,
        marginBottom: 16,
        padding: 12,
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 2 },
        //shadowOpacity: 0.08,
        borderWidth: 1,
        borderColor: '#e5e7eb', // light gray border
        shadowRadius: 6,
        //elevation: 3, 
        minHeight: 110,
    },
    imageContainer: {
        width: 105,
        height: 105,
        backgroundColor: '#f9fafb',
        borderRadius: 8,
        alignItems: 'center',
        justifyContent: 'center',
        position: 'relative', // Allows savings tag to float on the image
    },
    image: {
        width: '90%',
        height: '90%',
    },
    savings: {
        position: 'absolute',
        top: 6,
        left: 6,
        backgroundColor: '#dcfce7', // Soft mint/money green
        paddingVertical: 2,
        paddingHorizontal: 8,
        borderRadius: 12, 
    },
    savingsText: {
        color: '#166534', // Deep forest green
        fontWeight: '800',
        fontSize: 10,
        textTransform: 'uppercase',
        letterSpacing: 0.3,
    },
    infoContainer: {
        flex: 1, // Fills the remaining width on the right
        marginLeft: 12,
        justifyContent: 'space-between', // Pushes title to top and price to bottom
    },
    name: {
        fontSize: 14,
        flexShrink: 1,
        fontWeight: '700',
        color: '#1f2937',
    },
    description: {
        fontSize: 12,
        color: '#6b7280',
        marginTop: 2,
    },
    package_size: {
        fontSize: 13,
        color: '#4b5563',
        marginTop: 4,
        fontWeight: '500',
    },
    priceSection: {
        marginTop: 6,
    },
    priceRow: {
        flexDirection: 'row',
        alignItems: 'baseline',
        gap: 8,
    },
    price: {
        fontSize: 17,
        fontWeight: '800',
        color: '#111827',
    },
    originalPrice: {
        fontSize: 12,
        color: '#9ca3af',
        textDecorationLine: 'line-through',
    },
    pricePerUnit: {
        fontSize: 11,
        color: '#6b7280',
        fontWeight: '500',
        marginTop: 2,
    },
})