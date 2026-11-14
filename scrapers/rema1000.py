import re
import json
import yaml
import concurrent.futures
from datetime import datetime, timezone

import requests

from utils.llm_utils import LLMOperator


class Rema1000Scraper:
    def __init__(self, session: requests.Session = None):
        self.session = requests.Session()
        self.session.headers.update(
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json"
        })
        self.package_size_pattern = re.compile(r"(\d+(?:[.,]\d+)?(?:\s*-\s*\d+(?:[.,]\d+)?)?\s*(?:kg|g|ml|cl|l|liter|stk\.?|pk\.?))", re.IGNORECASE)
        self.price_per_unit_pattern = re.compile(
            r"\b(?:pr\.?\s*|maks\.?\s*pr\.?|max\.?\s*pr\.?)(kg|liter|l|stk\.?|vask)\s*(?:max\.?)?[:\s]*(\d+(?:[.,]\d+)?)"
            r"|\b(kg[- ]?pris|literpris|stk[- ]?pris)\s*(?:max\.?)?[:\s]*(\d+(?:[.,]\d+)?)"
            r"|(\d+(?:[.,]\d+)?)\s*(?:kr\.?|dkk)?\s*(?:pr\.?|/)\s*(kg|liter|l|stk\.?|vask)\b",
            re.IGNORECASE
        )

    def extract_package_size(self, item : dict) -> str | None:
        quantity = item.get("quantity")
        unit = quantity.get("unit").get("symbol") 
        size_obj = quantity.get("size")
        pieces_obj = quantity.get("pieces")
        description = item.get("description")

        s_from = size_obj.get("from")
        s_to = size_obj.get("to")
        p_from = pieces_obj.get("from") or 1
        p_to = pieces_obj.get("to") or 1

        # Case 1: Multi-pack with volume/weight (e.g., 24 x 33 cl, 3 x 65 g)
        if p_from > 1 and unit and unit != "pcs" and s_from:
            return f"{p_from} X {s_from} {unit}"

        # Case 2: Standard weight or volume (g, kg, ml, l) 
        if unit and unit != "pcs" and s_from:
            from_str = f"{s_from:g}" if isinstance(s_from, (int, float)) else str(s_from)
            to_str = f"{s_to:g}" if isinstance(s_to, (int, float)) else str(s_to)

            base_size = f"{from_str} - {to_str} {unit}" if s_from != s_to and s_to else f"{from_str} {unit}"
            return base_size

        # Case 3: Multiple pieces/count (e.g., 10 stk.)
        if p_from > 1:
            if p_from != p_to and p_to:
                return f"{p_from}-{p_to} pcs."
            return f"{p_from} pcs."

        # Case 4: Fallback to getting data from description (e.g. "20-43 stk.", "700-750 ml", "1.5 l")
        match = self.package_size_pattern.search(description)
        if match:
            return match.group(1).strip()

        # Single items with no physical weight (e.g., 1 Christmas calendar or frying pan)
        return None

    def extract_price_per_unit(self, item: dict, price: float) -> str | None:
        description = item.get("description")

        # Case 1: Check if the price per unit is explicitly provided in the description
        match = self.price_per_unit_pattern.search(description)
        if match:
            val = match.group(2) or match.group(4) or match.group(5)
            raw_unit = match.group(1) or match.group(3) or match.group(6).lower()

            # Normalize unit name
            unit = "kg" if "kg" in raw_unit else "l" if "l" in raw_unit else "vask" if "vask" in raw_unit else "stk."
            val = float(val.replace(",", "."))
            return f"{val:.2f} DKK/{unit}"

        # Case 2: If not explicitly provided, calculate price per unit based on package size
        if price and price > 0:
            q = item.get("quantity")
            size_obj = q.get("size")
            pieces_obj = q.get("pieces")
            unit_obj = q.get("unit")
            si = unit_obj.get("si")

            s_from = size_obj.get("from")
            p_from = pieces_obj.get("from") or 1
            factor = si.get("factor") 
            si_symbol = si.get("symbol")

            # 2a. Physical weight/volume
            if s_from and factor and si_symbol and si_symbol != "pcs":
                total_si = p_from * s_from * factor
                if total_si > 0:
                    price_per_unit = price / total_si
                    return f"{price_per_unit:.2f} DKK/{si_symbol}"

            # 2b. Piece counts (either in pieces: 10, or in size: 10 with unit: pcs)
            item_count = p_from if p_from > 1 else (s_from if si_symbol == "pcs" and s_from and s_from > 1 else 1)
            if item_count > 1:
                price_per_unit = price / item_count
                return f"{price_per_unit:.2f} DKK/stk."

        # Case 3: Single item with no measurements
        return None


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
            return []

        except ValueError:
            print("Error: REMA 1000 did not return valid JSON.")
            return []

        except KeyError as e:
            print(f"Error parsing Rema 1000 data. Missing key: {e}")
            return []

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
        print(f"Scanned {item_name}: {scan_result}")

        current_price = scan_result.get("price")
        normal_price = scan_result.get("normal_price")

        savings = 0.0
        discount_pct = 0.0

        if normal_price and current_price < normal_price:
            savings = round(normal_price - current_price, 2)
            discount_pct = round((savings / normal_price) * 100, 1)

        package_size = scan_result.get("weight")
        price_per_unit = scan_result.get("price_per_unit")
        image_url = scan_result.get("image_url")
        
        if scan_result and scan_result.get("is_on_sale"):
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
        return None

    def fetch_all_deals_fast(self, watchlist):
        """Fetches all items in the watchlist at the same time using threads."""
        session = requests.Session()
        deals_found = []

        # This runs up to 20 requests at the exact same time
        with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
            results = executor.map(self.check_item, watchlist)

        for res in results:
            if res:
                deals_found.append(res)
                
        return deals_found

    def iso_to_datetime(self, date_str: str) -> datetime:
        """ Converts eTilbudsavis ISOD string to timezone-aware datetime object."""
        if date_str and date_str.endswith("+0000"):
            date_str = date_str[:-2] + ":" + date_str[-2:]  # Convert +0000 to +00:00 

        return datetime.fromisoformat(date_str)

    def get_active_rema_catalog(self):
        """Fetches the active catalog from REMA 1000's API."""
        url = "https://api.etilbudsavis.dk/v2/catalogs?dealer_ids=11deC"
        try:
            response = self.session.get(url)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            print(f"Network error fetching active catalog: {e}")
            return None

        response_data = response.json()
        now = datetime.now(timezone.utc)
        
        for catalog in response_data:
            valid_from = self.iso_to_datetime(catalog.get("run_from"))
            valid_to = self.iso_to_datetime(catalog.get("run_till"))

            if valid_from <= now <= valid_to and "uge" in catalog.get("label", "").lower():
                return catalog

        return response_data[0] if response_data else None

    def get_rema_flyer_deals(self):
        """Fetches all items from REMA 1000's active flyer using eTilbudsavis API"""
        active_catalog = self.get_active_rema_catalog()

        if not active_catalog:
            print("No active catalog found.")
            return []

        catalog_id = active_catalog.get("id")
        all_deals = []
        offset = 0
        limit = 100

        while True:
            url = f"https://api.etilbudsavis.dk/v2/offers?catalog_ids={catalog_id}&limit={limit}&offset={offset}"
            try:
                response = self.session.get(url)
                response.raise_for_status()
            except requests.exceptions.RequestException as e:
                print(f"Network error fetching flyer deals: {e}")
                break

            response_data = response.json()

            if not response_data:
                break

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
                package_size = self.extract_package_size(item)
                price_per_unit = self.extract_price_per_unit(item, current_price)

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

            offset += limit
            print(f"Fetched {len(all_deals)} Føtex deals so far...")

        return all_deals

    def format_recommended_items(self, llm_recommendations: str, all_deals: list):
        """Parses the LLM JSON output and matches against fetched deals from API using IDs"""
        cleaned_json = re.sub(r"^```json\s*|\s*```$", "", llm_recommendations.strip(), flags=re.MULTILINE)

        try:
            recommended_items = json.loads(cleaned_json)
        except json.JSONDecodeError as e:
            print(f"Error parsing LLM output as JSON: {e}")
            return []

        # Create a hash table for fast lookup
        all_deals_hash_table = {str(item["id"]): item for item in all_deals}

        validated_items = []
        seen_ids = set()

        for item in recommended_items:
            item_id = str(item.get("id"))

            # LLM hallucination check
            if item_id not in all_deals_hash_table:
                print(f"❌ Warning: Item with ID {item_id} not found in the original deals. This might be a hallucination by the LLM.")
                continue

            if item_id in seen_ids:
                continue

            seen_ids.add(item_id)
            validated_items.append(all_deals_hash_table[str(item_id)])

        return validated_items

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
        llm_operator = LLMOperator()
        watchlist_config_path = "config/rema_watchlist_config.yaml"
        watchlist_deals = self.analyze_rema_watchlist(watchlist_config_path)

        flyer_deals = self.get_rema_flyer_deals()

        llm_recommendations = llm_operator.analyze_deals_with_llm(deals=flyer_deals, mode=mode, exclude_items=watchlist_deals)

        print("LLM Recommendations (raw):")
        print(llm_recommendations)
        
        validated_recommendations = self.format_recommended_items(llm_recommendations, flyer_deals)

        return watchlist_deals + validated_recommendations


if __name__ == "__main__":
    scraper = Rema1000Scraper()
    result = scraper.analyze_rema_deals()
    print(result)