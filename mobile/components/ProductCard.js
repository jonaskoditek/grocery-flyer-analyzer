import { View, Text, Image, StyleSheet } from 'react-native';

export default function ProductCard({ deal }) {
    return (
        <View style={styles.card}> 

            <Image 
                source={{ uri: deal.image_url}}
                style={styles.image}
            />

            <View style={styles.infoContainer}>
                <Text style={styles.name} numberOfLines={2}>
                    {deal.name}
                </Text>

                <View style={styles.priceRow}>
                    <Text style={styles.price}>{deal.price} DKK</Text>

                    {/* Render savings badge if available */}
                    {deal.savings > 0 ? (
                    <View style={styles.savingsBadge}>
                        <Text style={styles.savingsText}>Save {deal.savings} DKK</Text>
                    </View>
                    ) : null}
                    
                    {deal.price_per_unit > 0 ? (
                        <Text style={styles.pricePerUnit}>{deal.price_per_unit}</Text>
                    ) : null
                    }
                </View>

                {deal.weight ? <Text style={styles.subtext}>{deal.weight}</Text> : null}
            </View>
        </View>
    )
}

const styles = StyleSheet.create({
    card: {

    },
    image: {
        width: 80,
        height: 80,
        borderRadius: 8,
        backgroundColor: '#f3f4f6', // gray placeholder while image loads
    },
    infoContainer: {
        flex: 1,
        marginLedt: 12,
        justifyContent: 'center',
    }
})