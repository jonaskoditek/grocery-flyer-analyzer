from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest
import requests

from scrapers.rema1000 import Rema1000Scraper


def _make_scraper() -> Rema1000Scraper:
    return Rema1000Scraper(llm_operator=MagicMock(), etilbusdavis_client=MagicMock())


def test_search_rema1000_active_campaign_and_regular_price():
    scraper = _make_scraper()
    now = datetime.now(timezone.utc)
    past = (now - timedelta(days=2)).isoformat()
    future = (now + timedelta(days=2)).isoformat()

    payload = {
        "data": [
            {
                "images": [{"medium": "https://example.com/skyr.jpg"}],
                "underline": "1000 g / 12.00 kr. pr. kg",
                "prices": [
                    {
                        "price": 20.0,
                        "is_campaign": False,
                        "starting_at": past,
                        "ending_at": future,
                        "compare_unit_price": "12.00",
                        "compare_unit": "kg",
                    },
                    {
                        "price": 12.0,
                        "is_campaign": True,
                        "starting_at": past,
                        "ending_at": future,
                        "compare_unit_price": "12.00",
                        "compare_unit": "kg",
                    },
                ],
            }
        ]
    }

    resp = MagicMock()
    resp.json.return_value = payload
    resp.raise_for_status.return_value = None
    scraper.session = MagicMock()
    scraper.session.get.return_value = resp

    result = scraper.search_rema1000(123, "Skyr")
    assert result == {
        "price": 12.0,
        "normal_price": 20.0,
        "savings": 8.0,
        "is_on_sale": True,
        "image_url": "https://example.com/skyr.jpg",
        "price_per_unit": "12.00 kr./kg",
        "weight": "1000 g",
    }


@pytest.mark.parametrize(
    ("setup_resp", "expected"),
    [
        (lambda r: setattr(r.json, "return_value", {"data": []}), {"name": "Skyr", "status": "Not Found", "price": 0.0}),
        (lambda r: setattr(r, "side_effect", requests.exceptions.RequestException("timeout")), None),
        (lambda r: setattr(r.json, "side_effect", ValueError("bad json")), None),
        (lambda r: setattr(r.json, "return_value", {"data": [{"images": []}]}), None),
    ],
)
def test_search_rema1000_not_found_and_error_handling(setup_resp, expected):
    scraper = _make_scraper()
    resp = MagicMock()
    resp.raise_for_status.return_value = None
    setup_resp(resp)

    scraper.session = MagicMock()
    if isinstance(getattr(resp, "side_effect", None), Exception):
        scraper.session.get.side_effect = resp.side_effect
    else:
        scraper.session.get.return_value = resp

    assert scraper.search_rema1000(123, "Skyr") == expected


@pytest.mark.parametrize(
    ("scan_result", "expected"),
    [
        (
            {
                "price": 12.0,
                "normal_price": 20.0,
                "is_on_sale": True,
                "weight": "1000 g",
                "price_per_unit": "12.00 kr./kg",
                "image_url": "https://example.com/skyr.jpg",
            },
            {
                "id": 123,
                "store": "REMA 1000",
                "name": "Skyr",
                "current_price": 12.0,
                "normal_price": 20.0,
                "savings": 8.0,
                "discount_pct": 40.0,
                "package_size": "1000 g",
                "price_per_unit": "12.00 kr./kg",
                "image_url": "https://example.com/skyr.jpg",
            },
        ),
        ({"price": 20.0, "normal_price": 20.0, "is_on_sale": False}, None),
        (None, None),
    ],
)
def test_check_item_handles_sale_non_sale_and_error_result(monkeypatch, scan_result, expected):
    scraper = _make_scraper()
    monkeypatch.setattr(scraper, "search_rema1000", lambda item_id, name: scan_result)

    assert scraper.check_item({"id": 123, "display_name": "Skyr"}) == expected


@pytest.mark.parametrize(
    ("mode", "expect_watchlist"),
    [
        ("fitness", True),
        ("treats", False),
    ],
)
def test_analyze_rema_deals_mode_controls_watchlist_and_exclusion(monkeypatch, mode, expect_watchlist):
    watchlist_deals = [{"id": "w1", "name": "Havregryn", "savings": 5.0}]
    flyer_deals = [{"id": "f1", "name": "Kylling", "current_price": 25.0}]
    llm_validated = [{"id": "f1", "name": "Kylling", "current_price": 25.0}]

    mock_llm = MagicMock()
    mock_llm.analyze_deals_with_llm.return_value = '{"deals": []}'
    mock_llm.format_recommended_items.return_value = llm_validated

    mock_client = MagicMock()
    mock_client.rema1000_dealer_id = "11deC"
    mock_client.get_all_flyer_deals.return_value = flyer_deals

    scraper = Rema1000Scraper(llm_operator=mock_llm, etilbusdavis_client=mock_client)
    watchlist_mock = MagicMock(return_value=watchlist_deals)
    monkeypatch.setattr(scraper, "analyze_rema_watchlist", watchlist_mock)

    result = scraper.analyze_rema_deals(mode=mode)

    if expect_watchlist:
        watchlist_mock.assert_called_once()
        mock_llm.analyze_deals_with_llm.assert_called_once_with(
            deals=flyer_deals, mode=mode, exclude_items=watchlist_deals
        )
        assert result == watchlist_deals + llm_validated
    else:
        watchlist_mock.assert_not_called()
        mock_llm.analyze_deals_with_llm.assert_called_once_with(
            deals=flyer_deals, mode=mode, exclude_items=[]
        )
        assert result == llm_validated
