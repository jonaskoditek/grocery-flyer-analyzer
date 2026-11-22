import json
import re

import requests

from scrapers.etilbudsavis import EtilbudsavisClient
from utils.llm_utils import LLMOperator


class LidlScraper:
    def __init__(self,
                llm_operator: LLMOperator | None = None,
                 etilbusdavis_client: EtilbudsavisClient | None = None):
        self.etilbudsavis_client = etilbusdavis_client or EtilbudsavisClient()
        self.llm_operator = llm_operator or LLMOperator()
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
        

        response = self.session.get(url, headers=self.session.headers)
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
        
    def analyze_lidl_deals(self, mode: str = "fitness"):
        all_deals = self.etilbudsavis_client.get_all_flyer_deals(self.etilbudsavis_client.lidl_dealer_id)

        llm_recommendations = self.llm_operator.analyze_deals_with_llm(all_deals, mode=mode)

        validated_recommendations = self.llm_operator.format_recommended_items(llm_recommendations, all_deals)

        # print the recommendations in a user-friendly format
        print("\n" + "="*50)
        print("🤖 GEMINI RECOMMENDATIONS")
        for item in validated_recommendations:
            print(f" - {item['name']} ({item['id']}): {item['current_price']} kr., {item['package_size']}, {item['price_per_unit']}")

        return validated_recommendations

