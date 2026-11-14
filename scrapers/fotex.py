import json
import re
from datetime import datetime, timezone

import requests

from utils.llm_utils import LLMOperator


class FotexScraper:
    def __init__(self):
        self.session = requests.Session()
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
        self.package_size_pattern = re.compile(r"(\d+(?:[.,]\d+)?(?:\s*-\s*\d+(?:[.,]\d+)?)?\s*(?:kg|g|ml|cl|l|liter|stk\.?|pk\.?))", re.IGNORECASE)
        self.price_per_unit_pattern = re.compile(
            r"\b(?:pr\.?\s*|maks\.?\s*pr\.?|max\.?\s*pr\.?)(kg|liter|l|stk\.?|vask)\s*(?:max\.?)?[:\s]*(\d+(?:[.,]\d+)?)"
            r"|\b(kg[- ]?pris|literpris|stk[- ]?pris)\s*(?:max\.?)?[:\s]*(\d+(?:[.,]\d+)?)"
            r"|(\d+(?:[.,]\d+)?)\s*(?:kr\.?|dkk)?\s*(?:pr\.?|/)\s*(kg|liter|l|stk\.?|vask)\b",
            re.IGNORECASE
        )

    def iso_to_datetime(self, date_str: str) -> datetime:
        """ Converts eTilbudsavis ISOD string to timezone-aware datetime object."""
        if date_str and date_str.endswith("+0000"):
            date_str = date_str[:-2] + ":" + date_str[-2:]  # Convert +0000 to +00:00 

        return datetime.fromisoformat(date_str)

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

        # # save to json for debugging purposes
        # with open("fotex_response.json", "w", encoding="utf-8") as f:
        #     json.dump(response_data, f, ensure_ascii=False, indent=4)

        return all_deals

    def get_active_fotex_catalog(self):
        url = "https://api.etilbudsavis.dk/v2/catalogs?dealer_ids=bdf5A"
        response = self.session.get(url)
        response.raise_for_status()
        response_data = response.json()

        now = datetime.now(timezone.utc)
        for catalog in response_data:
            valid_from = self.iso_to_datetime(catalog.get("run_from"))
            valid_to = self.iso_to_datetime(catalog.get("run_till"))

            if valid_from <= now <= valid_to and "uge" in catalog.get("label", "").lower():
                return catalog

        return response_data[0] if response_data else []

    def search_all_fotex_deals(self) -> list:
        """ Fetches and normalizes all deals from acitve Fotex flyer
        Returns:
            list: A list of dictionaries containing normalized deal data.
        """
        active_catalog = self.get_active_fotex_catalog()
        if not active_catalog:
            print("No active Fotex catalog found.")
            return []

        catalog_id = active_catalog.get("id")
        all_deals = []
        offset = 0
        limit = 100

        while True:
            url = f"https://api.etilbudsavis.dk/v2/offers?catalog_ids={catalog_id}&limit={limit}&offset={offset}"
            response = self.session.get(url)
            response.raise_for_status()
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

            offset += len(response_data)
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


    def analyze_fotex_deals(self, mode: str = "fitness"):
        llm_operator = LLMOperator()

        all_deals = self.search_all_fotex_deals()

        llm_recommendations = llm_operator.analyze_deals_with_llm(all_deals, mode=mode)

        validated_recommendations = self.format_recommended_items(llm_recommendations, all_deals)

        return validated_recommendations


if __name__ == "__main__":
    fotex_scraper = FotexScraper()

    recommendations = fotex_scraper.analyze_fotex_deals()



