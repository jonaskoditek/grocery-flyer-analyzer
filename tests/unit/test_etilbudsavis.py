from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest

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


@pytest.mark.parametrize(
    ("item", "expected"),
    [
        (
            {
                "quantity": {"size": {"from": 500, "to": 500}, "unit": {"symbol": "g"}, "pieces": {"from": 1, "to": 1}},
                "description": "",
            },
            "500 g",
        ),
        (
            {
                "quantity": {"size": {"from": 33, "to": 33}, "unit": {"symbol": "cl"}, "pieces": {"from": 24, "to": 24}},
                "description": "",
            },
            "24 X 33 cl",
        ),
        (
            {
                "quantity": {"size": {"from": 500, "to": 750}, "unit": {"symbol": "g"}, "pieces": {"from": 1, "to": 1}},
                "description": "",
            },
            "500 - 750 g",
        ),
        (
            {
                "quantity": {"size": {"from": None, "to": None}, "unit": {"symbol": "pcs"}, "pieces": {"from": 4, "to": 6}},
                "description": "",
            },
            "4-6 pcs.",
        ),
        (
            {
                "quantity": {"size": {"from": None, "to": None}, "unit": {"symbol": None}, "pieces": {"from": 1, "to": 1}},
                "description": "Frisk mælk 1.5 l i karton",
            },
            "1.5 l",
        ),
        (
            {
                "quantity": {"size": {"from": None, "to": None}, "unit": {"symbol": None}, "pieces": {"from": 1, "to": 1}},
                "description": "Stegepande",
            },
            None,
        ),
    ],
)
def test_extract_package_size_variants(item, expected):
    client = EtilbudsavisClient()
    assert client.extract_package_size(item) == expected


@pytest.mark.parametrize(
    ("item", "price", "expected"),
    [
        (
            {"description": "Pr. kg max. 49,90", "quantity": {}},
            25.0,
            "49.90 DKK/kg",
        ),
        (
            {"description": "29.50 kr./l i denne uge", "quantity": {}},
            15.0,
            "29.50 DKK/l",
        ),
        (
            {
                "description": "",
                "quantity": {
                    "unit": {"si": {"symbol": "kg", "factor": 0.001}},
                    "size": {"from": 500},
                    "pieces": {"from": 1},
                },
            },
            15.0,
            "30.00 DKK/kg",
        ),
        (
            {
                "description": "",
                "quantity": {
                    "unit": {"si": {"symbol": "pcs", "factor": 1}},
                    "size": {"from": 10},
                    "pieces": {"from": 1},
                },
            },
            25.0,
            "2.50 DKK/stk.",
        ),
        (
            {
                "description": "",
                "quantity": {"unit": {"si": {}}, "size": {"from": None}, "pieces": {"from": 1}},
            },
            20.0,
            None,
        ),
    ],
)
def test_extract_price_per_unit_variants(item, price, expected):
    client = EtilbudsavisClient()
    assert client.extract_price_per_unit(item, price) == expected


def test_fetch_catalog_offers_paginates_and_normalizes():
    client = EtilbudsavisClient()
    page_1 = [_make_offer(f"o{i}", f"Item {i}", 10.0) for i in range(100)]
    no_discount_offer = _make_offer("o100", "Item 100", 20.0)
    no_discount_offer["pricing"] = {"price": 20.0, "pre_price": 20.0}
    page_2 = [no_discount_offer]

    requested_urls = []

    def fake_get(url):
        requested_urls.append(url)
        if "offset=0" in url:
            return _mock_response(page_1)
        return _mock_response(page_2)

    client.session = MagicMock()
    client.session.get.side_effect = fake_get

    deals = client._fetch_catalog_offers("cat_1", "71c90")
    assert len(deals) == 101
    assert len(requested_urls) == 2
    assert "offset=0" in requested_urls[0]
    assert "offset=100" in requested_urls[1]
    assert deals[0]["savings"] == 5.0
    assert deals[0]["discount_pct"] == 33.3
    assert deals[100]["normal_price"] is None
    assert deals[100]["savings"] == 0.0
