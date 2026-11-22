from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

from scrapers.etilbudsavis import EtilbudsavisClient


class InMemoryCache:
    def __init__(self):
        self.store = {}

    def get(self, key: str):
        return self.store.get(key)

    def set(self, key: str, value: dict):
        self.store[key] = value


def _make_offer(offer_id: str, heading: str, price: float) -> dict:
    return {
        "id": offer_id,
        "heading": heading,
        "description": "500 g",
        "dealer": {"name": "Lidl"},
        "pricing": {"price": price, "pre_price": price + 5},
        "quantity": {
            "unit": {"symbol": "g", "si": {"symbol": "kg", "factor": 0.001}},
            "size": {"from": 500, "to": 500},
            "pieces": {"from": 1, "to": 1},
        },
        "images": {"view": f"https://example.com/{offer_id}.jpg"},
    }


def _mock_response(payload):
    resp = MagicMock()
    resp.json.return_value = payload
    resp.raise_for_status.return_value = None
    return resp


def test_get_active_catalogs_filters_by_time_and_offer_count():
    now = datetime.now(timezone.utc)
    past = (now - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%S+0000")
    yesterday = (now - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S+0000")
    future = (now + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%S+0000")
    later = (now + timedelta(days=5)).strftime("%Y-%m-%dT%H:%M:%S+0000")

    catalogs = [
        {"id": "active_food", "label": "Uge 48", "offer_count": 100, "run_from": past, "run_till": future},
        {"id": "active_extra", "label": "Fast lav pris", "offer_count": 50, "run_from": past, "run_till": future},
        {"id": "empty_mag", "label": "Magasin", "offer_count": 0, "run_from": past, "run_till": future},
        {"id": "expired", "label": "Uge 47", "offer_count": 120, "run_from": past, "run_till": yesterday},
        {"id": "upcoming", "label": "Uge 49", "offer_count": 110, "run_from": future, "run_till": later},
    ]

    client = EtilbudsavisClient()
    client.session = MagicMock()
    client.session.get.return_value = _mock_response(catalogs)

    active = client.get_active_catalogs("71c90")
    assert [c["id"] for c in active] == ["active_food", "active_extra"]

def test_get_all_flyer_deals_same_catalog_id_and_different_offer_count_triggers_cache_refresh():
    now = datetime.now(timezone.utc)
    past = (now - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%S+0000")
    future = (now + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%S+0000")

    cache = InMemoryCache()
    client = EtilbudsavisClient(cache=cache)

    current_catalogs = [
        {"id": "cat_a", "label": "Fast lav pris", "offer_count": 1, "run_from": past, "run_till": future}
    ]
    current_offers = [_make_offer("o1", "Skyr", 15.0)]
    offer_calls = []

    def fake_get(url):
        if "v2/catalogs" in url:
            return _mock_response(current_catalogs)
        offer_calls.append(url)
        return _mock_response(current_offers)

    client.session = MagicMock()
    client.session.get.side_effect = fake_get

    # 1. Initial fetch populates cache with offer_count=1
    deals_1 = client.get_all_flyer_deals("71c90")
    assert [d["id"] for d in deals_1] == ["o1"]
    assert len(offer_calls) == 1

    # 2. Same catalog_id, but offer_count increases to 2 -> must re-fetch and update cache
    current_catalogs[0]["offer_count"] = 2
    current_offers = [_make_offer("o1", "Skyr", 15.0), _make_offer("o2", "Milk", 10.0)]
    offer_calls.clear()

    deals_2 = client.get_all_flyer_deals("71c90")
    assert [d["id"] for d in deals_2] == ["o1", "o2"]
    assert len(offer_calls) == 1
    assert cache.store["etilbudsavis_71c90"]["catalogs"]["cat_a"]["offer_count"] == 2

    # 3. Subsequent call with offer_count=2 hits refreshed cache
    offer_calls.clear()
    deals_3 = client.get_all_flyer_deals("71c90")
    assert [d["id"] for d in deals_3] == ["o1", "o2"]
    assert offer_calls == []

def test_get_all_flyer_deals_caches_per_catalog_prunes_expired_and_dedups():
    now = datetime.now(timezone.utc)
    past = (now - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%S+0000")
    future = (now + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%S+0000")

    cache = InMemoryCache()
    client = EtilbudsavisClient(cache=cache)

    cat_a = {"id": "cat_a", "label": "Uge 47", "offer_count": 2, "run_from": past, "run_till": future}
    cat_b = {"id": "cat_b", "label": "Fast lav pris", "offer_count": 1, "run_from": past, "run_till": future}
    cat_c = {"id": "cat_c", "label": "Uge 48", "offer_count": 1, "run_from": past, "run_till": future}

    offer_calls = []

    def fake_get(url):
        if "v2/catalogs" in url:
            return _mock_response(current_catalogs)
        offer_calls.append(url)
        if "catalog_ids=cat_a" in url:
            return _mock_response([_make_offer("o1", "Skyr", 15.0), _make_offer("o2", "Milk", 10.0)])
        if "catalog_ids=cat_b" in url:
            # o2 overlaps with cat_a to verify deduplication
            return _mock_response([_make_offer("o2", "Milk", 10.0), _make_offer("o3", "Oats", 12.0)])
        if "catalog_ids=cat_c" in url:
            return _mock_response([_make_offer("o4", "Eggs", 20.0)])
        return _mock_response([])

    client.session = MagicMock()
    client.session.get.side_effect = fake_get

    # 1. First fetch: fetches offers for both cat_a and cat_b
    current_catalogs = [cat_a, cat_b]
    deals_1 = client.get_all_flyer_deals("71c90")
    assert [d["id"] for d in deals_1] == ["o1", "o2", "o3"]
    assert len(offer_calls) == 2

    # 2. Second fetch with same catalogs: 0 offer calls
    offer_calls.clear()
    deals_2 = client.get_all_flyer_deals("71c90")
    assert [d["id"] for d in deals_2] == ["o1", "o2", "o3"]
    assert offer_calls == []

    # 3. cat_a expires, cat_c becomes active, cat_b stays unchanged -> only cat_c is fetched, cat_a is pruned
    current_catalogs = [cat_b, cat_c]
    offer_calls.clear()
    deals_3 = client.get_all_flyer_deals("71c90")
    assert [d["id"] for d in deals_3] == ["o2", "o3", "o4"]
    assert len(offer_calls) == 1
    assert "catalog_ids=cat_c" in offer_calls[0]
    assert set(cache.store["etilbudsavis_71c90"]["catalogs"].keys()) == {"cat_b", "cat_c"}
