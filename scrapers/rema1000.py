import re
import json
import yaml
import concurrent.futures
from datetime import datetime, timezone

import requests

from utils.llm_utils import LLMOperator
from scrapers.etilbudsavis import EtilbudsavisClient


class Rema1000Scraper:
    def __init__(self,
                llm_operator: LLMOperator | None = None,
                etilbusdavis_client: EtilbudsavisClient | None = None):
        self.session = requests.Session()
        self.etilbudsavis_client = etilbusdavis_client or EtilbudsavisClient()
        self.llm_operator = llm_operator or LLMOperator()
        self.session.headers.update(
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json"
        })

    def search_rema1000(self, id: int, product_name: str | None = None):
        """
        Fetches product data from REMA 1000's internal JSON API.
        """
        url = f"https://api.digital.rema1000.dk/api/search/products?query={id}&page=1&per_page=1"


        try:
            # If a session is provided, use it to reuse the connection. Otherwise use requests.get
            if self.session:
                response = self.session.get(url)
            else:
                response = requests.get(url, headers=self.session.headers)
                
            response.raise_for_status() # Raise an error if the request fails

            # parse the JSON response
            json_data = response.json()

            # # save the json for debugging purposes
            # with open("rema1000_response.json", "w", encoding="utf-8") as f:
            #     json.dump(json_data, f, ensure_ascii=False, indent=4)

            # Access the list of products located in the "data" array
            products = json_data.get('data', [])

            if not products:
                return {"name": product_name, "status": "Not Found", "price": 0.0}

            item = products[0]  # Take the first product from the list
            item_image_url = item.get('images')[0].get('medium')

            prices_array = item.get('prices', [])
            price_per_unit = prices_array[0].get("compare_unit_price")
            unit = prices_array[0].get("compare_unit", "")
            price_per_unit = f"{price_per_unit} kr./{unit}" if price_per_unit else None

            underline = item.get("underline") or ""
            weight = underline.split(" / ")[0].strip() if " / " in underline else underline.strip()

            today_date = datetime.now(timezone.utc).date()
            current_price_obj = None
            regular_price_obj = None

            for price_object in prices_array:
                start_date_str = datetime.fromisoformat(price_object.get('starting_at')).date()
                end_date_str = datetime.fromisoformat(price_object.get('ending_at')).date()

                # Is the price active today?
                if start_date_str <= today_date <= end_date_str:
                    current_price_obj = price_object

                # Is this the standard non-campaign price?
                if not price_object.get("is_campaign"):
                    regular_price_obj = price_object

            is_on_sale = current_price_obj and current_price_obj.get("is_campaign", False)
            today_price = current_price_obj.get("price") if current_price_obj else 0.0
            normal_price = regular_price_obj.get("price") if regular_price_obj else today_price
            savings = round(normal_price - today_price, 2) if is_on_sale else 0.0
                
            return {
                "price" : today_price,
                "normal_price": normal_price,
                "savings": savings,
                "is_on_sale": is_on_sale,
                "image_url": item_image_url,
                "price_per_unit": price_per_unit,
                "weight": weight
            }

        except requests.exceptions.RequestException as e:
            print(f"Network error fetching from REMA1000: {e}")
            return None

        except ValueError:
            print("Error: REMA 1000 did not return valid JSON.")
            return None

        except (KeyError, IndexError) as e:
            print(f"Error parsing Rema 1000 data. Missing key/index: {e}")
            return None

    def print_deals_table(self, deals):
        if not deals:
            print("No deals found.")
            return
            
        print("\n" + "="*90)
        print(f"{'🛒 FOUND DEALS':^90}")
        print("="*90)
        print(f"{'Product Name':<35} | {'Status'}")
        print("-" * 90)
        
        for deal in deals:
            name = deal.get("name", "")[:34]
            print(f"{name:<35} | {'ON SALE'}")

    def check_item(self, item):
        item_id = item.get("id")
        item_name = item.get("display_name")
        scan_result = self.search_rema1000(item_id, item_name)

        if not isinstance(scan_result, dict) or not scan_result.get("is_on_sale"):
            return None

        current_price = scan_result.get("price")
        normal_price = scan_result.get("normal_price")
        if current_price is None:
            return None

        savings = 0.0
        discount_pct = 0.0

        if normal_price and current_price < normal_price:
            savings = round(normal_price - current_price, 2)
            discount_pct = round((savings / normal_price) * 100, 1)

        package_size = scan_result.get("weight")
        price_per_unit = scan_result.get("price_per_unit")
        image_url = scan_result.get("image_url")
        
        return {
            "id": item_id,
            "store": "REMA 1000",
            "name": item_name,
            "current_price": current_price,
            "normal_price": normal_price,
            "savings": savings,
            "discount_pct": discount_pct,
            "package_size": package_size,
            "price_per_unit": price_per_unit,
            "image_url": image_url
        }

    def fetch_all_deals_fast(self, watchlist):
        """Fetches all items in the watchlist at the same time using threads."""
        deals_found = []

        # This runs up to 20 requests at the exact same time
        with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
            results = executor.map(self.check_item, watchlist)

        for res in results:
            if res:
                deals_found.append(res)
                
        return deals_found

    def analyze_rema_watchlist(self, watchlist_path: str):
        """
        Analyzes a list of products from REMA 1000 and returns list of items on sale with their prices and savings.
        """
        # open the watchlist yaml 
        with open(watchlist_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)   
            
        watchlist = config.get("rema1000_watchlist", [])
        deals = []

        deals = self.fetch_all_deals_fast(watchlist)
        # sort the deals
        deals.sort(key=lambda x: x.get("savings", 0), reverse=True)

        return deals
    
    def analyze_rema_deals(self, mode: str = "fitness"):
        """
        Analyzes current deals from REMA 1000's active flyer and user's item watchlist.
        """
        watchlist_config_path = "config/rema_watchlist_config.yaml"
        watchlist_deals = (
            self.analyze_rema_watchlist(watchlist_config_path)
            if mode in ("fitness", "everyday")
            else []
        )

        flyer_deals = self.etilbudsavis_client.get_all_flyer_deals(self.etilbudsavis_client.rema1000_dealer_id)

        llm_recommendations = self.llm_operator.analyze_deals_with_llm(deals=flyer_deals, mode=mode, exclude_items=watchlist_deals)
        
        validated_recommendations = self.llm_operator.format_recommended_items(llm_recommendations, flyer_deals)

        return watchlist_deals + validated_recommendations


if __name__ == "__main__":
    scraper = Rema1000Scraper()
    result = scraper.analyze_rema_deals()
    print(result)