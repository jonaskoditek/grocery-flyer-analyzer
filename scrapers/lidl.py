import json
import re

import requests

from utils.llm_utils import LLMOperator


class LidlScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "*/*"
            }
        )

    def search_lidl_api(self, query: str, exact_target_name: str):
        """
        Searches Lidl's API.
        """
        # Replace spaces with '+' for the URL (e.g., "Penne Rigate" -> "Penne+Rigate")
        formatted_query = query.replace(" ", "+")
        
        # Inject the query into the API URL
        url = f"https://www.lidl.dk/q/api/search?q={formatted_query}&sort=price&fetchsize=48&locale=da_DK&assortment=DK&offset=0&version=2.1.0"
        

        response = requests.get(url, headers=self.session.headers)
        response.raise_for_status()
        json_data = response.json()
        
        # Navigate the JSON tree 
        products = json_data.get("items", [])
        
        for product in products:
            gridbox_data = product.get("gridbox", {}).get("data", {})
            if not gridbox_data:
                continue

            name_of_product = gridbox_data.get("fullTitle", "")

            # Match against the exact name from your YAML config
            if exact_target_name.lower() in name_of_product.lower():
                price = gridbox_data.get("price", {}).get("price", 0.0)
                return price

        return "Not Found"
        
    def get_all_flyer_deals(self):
        """
        Fetches ALL current deals/flyer items by paginating through the empty search query.
        """
        print("Fetching all current Lidl deals...")
        all_deals = []
        offset = 0
        fetchsize = 100
        
        while True:
            url = f"https://www.lidl.dk/q/api/search?assortment=DK&locale=da_DK&sort=price&fetchsize={fetchsize}&offset={offset}&version=2.1.0"
            
            try:
                response = self.session.get(url)
                response.raise_for_status()
                json_data = response.json()
                
                items = json_data.get("items", [])
                if not items:
                    break # No more items, reached the end
                    
                for item in items:
                    gridbox_data = item.get("gridbox", {}).get("data", {})
                    if not gridbox_data:
                        continue
                        
                    name = gridbox_data.get("fullTitle", "Unknown")
                    price_info = gridbox_data.get("price", {})
                    image_url = gridbox_data.get("image", {})
                    item_id = gridbox_data.get("itemId", "Unknown")
                    
                    current_price = price_info.get("price", 0.0)
                    discount_info = price_info.get("discount") or {}
                    old_price = discount_info.get("deletedPrice") or price_info.get("oldPrice", 0.0)

                    savings = 0.0
                    discount_pct = 0.0

                    if old_price and old_price > current_price:
                        original_price = float(old_price)
                        savings = round(price_info.get("absoluteDiscount") or (original_price - current_price), 2)
                        discount_pct = price_info.get("percentageDiscount") or (savings / original_price * 100)

                    weight = price_info.get("packaging", {}).get("text", "")
                    price_per_unit = price_info.get("basePrice", {}).get("text", "")
                    
                    all_deals.append({
                        "id": item_id,
                        "store": "Lidl",
                        "name": name,
                        "current_price": current_price,
                        "normal_price": old_price,
                        "savings": savings,
                        "discount_pct": discount_pct,
                        "package_size": weight,
                        "price_per_unit": price_per_unit,
                        "image_url": image_url
                    })
                
                print(f"Fetched {len(all_deals)} items so far...")
                offset += fetchsize
                
            except Exception as e:
                print(f"Lidl Error fetching deals at offset {offset}: {e}")
                break
                
        return all_deals

    def fetch_all_lidl_deals(self, query: str):

        url = "https://www.lidl.dk/q/api/search?assortment=DK&locale=da_DK&sort=price&fetchsize=48&offset=0&version=2.1.0"

        try:
            response = requests.get(url, headers=self.session.headers)
            response.raise_for_status()
            json_data = response.json()

            with open("lidl_deals.json", "w") as f:
                json.dump(json_data, f, indent=4)
                 
            return "Success"

        except Exception as e:
            print(f"Lidl Error: {e}")

    def format_recommended_items(self, llm_output: str, all_deals: list):
        """
        Parses the LLM output to extract JSON with the recommended items. Validates every item against 
        original scraped deals, and returns the final validated list of recommended items.

        inputs:
        - llm_output: str - The raw output from the LLM, expected to contain a JSON list of recommended items.
        - original_deals: list - The original list of deals scraped from Lidl's API.

        returns:
        - validated_deals: list - A list of validated recommended deals, each containing the product id, name, price, status, image url, and reason.
        """

        # Parse the LLM output to extract the JSON list of recommended items
        cleaned_json = re.sub(r"^```json\s*|\s*```$", "", llm_output.strip(), flags=re.MULTILINE)

        try:
            recommended_items = json.loads(cleaned_json)
        except json.JSONDecodeError as e:
            print(f"❌ Error: Failed to parse the LLM output as JSON. Details: {e}")
            return []

        # Create a hash table for fast lookup
        all_deals_hash_table = {int(item["id"]): item for item in all_deals}

        validated_deals = []
        seen_ids = set()

        for item in recommended_items:
            item_id = int(item.get("id"))

            # Hallucination check
            if item_id not in all_deals_hash_table:
                print(f"❌ Warning: Item with ID {item_id} not found in the original deals. This might be a hallucination by the LLM.")
                continue
                
            # Duplicate check
            if item_id in seen_ids:
                continue

            seen_ids.add(item_id)
            validated_deals.append(all_deals_hash_table[item_id])

        return validated_deals

    def analyze_lidl_deals(self, mode: str = "fitness"):
        llm_operator = LLMOperator()

        all_deals = self.get_all_flyer_deals()

        llm_recommendations = llm_operator.analyze_deals_with_llm(all_deals, mode=mode)

        validated_recommendations = self.format_recommended_items(llm_recommendations, all_deals)

        # print the recommendations in a user-friendly format
        print("\n" + "="*50)
        print("🤖 GEMINI RECOMMENDATIONS")
        for item in validated_recommendations:
            print(f" - {item['name']} ({item['id']}): {item['current_price']} kr., {item['package_size']}, {item['price_per_unit']}")

        return validated_recommendations

