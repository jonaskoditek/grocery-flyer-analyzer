import json
import re
from datetime import datetime, timezone

import requests

from utils.llm_utils import LLMOperator
from scrapers.etilbudsavis import EtilbudsavisClient


class FotexScraper:
    def __init__(self, 
                 llm_operator: LLMOperator | None = None,
                 etilbusdavis_client: EtilbudsavisClient | None = None):
        self.session = requests.Session()
        self.etilbudsavis_client = etilbusdavis_client or EtilbudsavisClient()
        self.llm_operator = llm_operator or LLMOperator()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "*/*",
                "Content-Type": "application/json; charset=UTF-8",
                "Origin": "https://www.foetex.dk",
                "Referer": "https://www.foetex.dk/",
                "X-Algolia-API-Key": "f3a34fc94874579eaf3cd39fef660948",
                "X-Algolia-Application-Id": "DRP4O45G5T"
            }
        )

    def search_fotex_api(self, query: str = "Mælk", limit: int = 2):
        url = "https://api.etilbudsavis.dk/v2/offers/search"

        params = {
            "query": query,
            "limit": limit,
            "dealer_ids": "bdf5A"
        }

        response = self.session.get(url, params=params)
        response.raise_for_status()

        response_data = response.json()

        all_deals = []

        for item in response_data:
            item_id = item.get("id")
            store = item.get("dealer").get("name")
            item_name = item.get("heading")

            current_price = item.get("pricing").get("price")
            normal_price = item.get("pricing").get("pre_price")
            savings = 0.0
            discount_pct = 0.0

            if normal_price and normal_price > current_price:
                savings = round(normal_price - current_price, 2)
                discount_pct = round((savings / normal_price) * 100, 1)
            else:
                normal_price = None  
                savings = 0.0  

            image_url = item.get("images").get("view")
            package_size = self.etilbudsavis_client.extract_package_size(item)
            price_per_unit = self.etilbudsavis_client.extract_price_per_unit(item, current_price)

            all_deals.append({
                "id": item_id,
                "store": store,
                "name": item_name,
                "current_price": current_price,
                "normal_price": normal_price,
                "savings": savings,
                "discount_pct": discount_pct,
                "package_size": package_size,
                "price_per_unit": price_per_unit,
                "image_url": image_url
            })

        # # save to json for debugging purposes
        # with open("fotex_response.json", "w", encoding="utf-8") as f:
        #     json.dump(response_data, f, ensure_ascii=False, indent=4)

        return all_deals

    def analyze_fotex_deals(self, mode: str = "fitness"):
        # Fetch all deals from the active flyer
        all_deals = self.etilbudsavis_client.get_all_flyer_deals(self.etilbudsavis_client.fotex_dealer_id)

        llm_recommendations = self.llm_operator.analyze_deals_with_llm(all_deals, mode=mode)

        validated_recommendations = self.llm_operator.format_recommended_items(llm_recommendations, all_deals)

        return validated_recommendations

if __name__ == "__main__":
    fotex_scraper = FotexScraper()

    recommendations = fotex_scraper.analyze_fotex_deals()



