import { View, Text, Image, StyleSheet } from 'react-native';

export default function ProductCard({ deal }) {
    return (
        <View style={styles.card}> 

            <Image 
                source={{ image_url: deal.image_url}}
                style={styles.image}
            />

            <View style={styles.infoContainer}>
                <Text style={styles.name}>{deal.name}</Text>
                <Text style={styles.price}>{deal.price}</Text>
                <Text>{deal.savings}</Text>
                <Text>{deal.status}</Text>
            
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