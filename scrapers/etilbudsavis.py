from datetime import datetime, timezone
import re

import requests
import json

from utils.cache import CacheBackend, NoOpCache

class EtilbudsavisClient:
    def __init__(self, cache: CacheBackend | None = None):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "*/*",
            "Content-Type": "application/json; charset=UTF-8",
            "Origin": "https://www.tilbudsavis.dk",
            "Referer": "https://www.tilbudsavis.dk/"
        })
        self.cache = cache or NoOpCache()
        self.fotex_dealer_id = "bdf5A"
        self.lidl_dealer_id = "71c90"
        self.rema1000_dealer_id = "11deC"
        self.package_size_pattern = re.compile(r"(\d+(?:[.,]\d+)?(?:\s*-\s*\d+(?:[.,]\d+)?)?\s*(?:kg|g|ml|cl|l|liter|stk\.?|pk\.?))", re.IGNORECASE)
        self.price_per_unit_pattern = re.compile(
            r"\b(?:pr\.?\s*|maks\.?\s*pr\.?|max\.?\s*pr\.?)(kg|liter|l|stk\.?|vask)\s*(?:max\.?)?[:\s]*(\d+(?:[.,]\d+)?)"
            r"|\b(kg[- ]?pris|literpris|stk[- ]?pris)\s*(?:max\.?)?[:\s]*(\d+(?:[.,]\d+)?)"
            r"|(\d+(?:[.,]\d+)?)\s*(?:kr\.?|dkk)?\s*(?:pr\.?|/)\s*(kg|liter|l|stk\.?|vask)\b",
            re.IGNORECASE
        )


    @staticmethod
    def iso_to_datetime(date_str: str) -> datetime:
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

    def get_active_catalogs(self, dealer_id: str) -> list[dict]:
        """Return all currently active catalogs with more than 0 offers."""
        url = f"https://api.etilbudsavis.dk/v2/catalogs?dealer_ids={dealer_id}"
        response = self.session.get(url)
        response.raise_for_status()
        response_data = response.json()

        now = datetime.now(timezone.utc)
        active_catalogs = []
        for catalog in response_data:
            run_from = catalog.get("run_from")
            run_till = catalog.get("run_till")
            if not run_from or not run_till:
                continue

            valid_from = self.iso_to_datetime(run_from)
            valid_to = self.iso_to_datetime(run_till)
            if valid_from <= now <= valid_to and (catalog.get("offer_count") or 0) > 0:
                active_catalogs.append(catalog)

        return active_catalogs

    def _normalize_offer(self, item: dict) -> dict:
        pricing = item.get("pricing") or {}
        current_price = pricing.get("price")
        normal_price = pricing.get("pre_price")
        savings = 0.0
        discount_pct = 0.0

        if normal_price and current_price is not None and normal_price > current_price:
            savings = round(normal_price - current_price, 2)
            discount_pct = round((savings / normal_price) * 100, 1)
        else:
            normal_price = None

        return {
            "id": item.get("id"),
            "store": (item.get("dealer") or {}).get("name"),
            "name": item.get("heading"),
            "current_price": current_price,
            "normal_price": normal_price,
            "savings": savings,
            "discount_pct": discount_pct,
            "package_size": self.extract_package_size(item),
            "price_per_unit": self.extract_price_per_unit(item, current_price),
            "image_url": (item.get("images") or {}).get("view"),
        }

    def _fetch_catalog_offers(self, catalog_id: str, dealer_id: str) -> list[dict]:
        """Paginate and normalize all offers for a single catalog."""
        deals = []
        offset = 0
        limit = 100

        while True:
            url = f"https://api.etilbudsavis.dk/v2/offers?catalog_ids={catalog_id}&limit={limit}&offset={offset}"
            response = self.session.get(url)
            response.raise_for_status()
            response_data = response.json()

            if not response_data:
                break

            deals.extend(self._normalize_offer(item) for item in response_data)
            print(f"Fetched {len(deals)} deals for {dealer_id} (catalog {catalog_id}) so far...")

            if len(response_data) < limit:
                break  # Last page reached; skip the extra empty request

            offset += len(response_data)

        return deals

    def get_all_flyer_deals(self, dealer_id: str) -> list[dict]:
        active_catalogs = self.get_active_catalogs(dealer_id)

        if not active_catalogs:
            print(f"No active catalogs found for dealer {dealer_id}.")
            return []

        cache_key = f"etilbudsavis_{dealer_id}"
        cached_doc = self.cache.get(cache_key) or {}
        cached_catalogs = cached_doc.get("catalogs")
        if not isinstance(cached_catalogs, dict):
            cached_catalogs = {}

        new_catalogs: dict[str, dict] = {}
        update_cache = False

        for catalog in active_catalogs:
            catalog_id = catalog.get("id")
            if not catalog_id:
                continue
            offer_count = catalog.get("offer_count")
            cached_catalog = cached_catalogs.get(catalog_id)

            if (
                isinstance(cached_catalog, dict)
                and cached_catalog.get("offer_count") == offer_count
                and isinstance(cached_catalog.get("deals"), list)
            ):
                print(f"Cache hit for {dealer_id} (catalog {catalog_id}).")
                deals = cached_catalog["deals"]
            else:
                deals = self._fetch_catalog_offers(catalog_id, dealer_id)
                update_cache = True

            new_catalogs[catalog_id] = {
                "label": catalog.get("label"),
                "offer_count": offer_count,
                "run_from": catalog.get("run_from"),
                "run_till": catalog.get("run_till"),
                "deals": deals,
            }

        if update_cache or set(new_catalogs.keys()) != set(cached_catalogs.keys()):
            self.cache.set(
                cache_key,
                {
                    "dealer_id": dealer_id,
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                    "catalogs": new_catalogs,
                },
            )

        all_deals = []
        seen_ids = set()
        for entry in new_catalogs.values():
            for deal in entry["deals"]:
                deal_id = deal.get("id")
                if deal_id is not None and deal_id in seen_ids:
                    continue
                if deal_id is not None:
                    seen_ids.add(deal_id)
                all_deals.append(deal)

        return all_deals

if __name__ == "__main__":
    scraper = EtilbudsavisClient()