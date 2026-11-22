import os

from fastapi.testclient import TestClient

os.environ.setdefault("GEMINI_API_KEY", "test-key")
os.environ.setdefault("CACHE_BACKEND", "none")

import api  # noqa: E402

client = TestClient(api.app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_lidl_deals_endpoint(monkeypatch):
    sample_deals = [{"id": "1", "store": "Lidl", "name": "Skyr", "current_price": 15.0}]
    captured_modes = []

    def fake_analyze(mode: str = "fitness"):
        captured_modes.append(mode)
        return sample_deals

    monkeypatch.setattr(api.lidl_scraper, "analyze_lidl_deals", fake_analyze)

    response = client.get("/lidl_deals?mode=everyday")
    assert response.status_code == 200
    assert captured_modes == ["everyday"]
    assert response.json() == {"deals": sample_deals, "count": 1}


def test_fotex_deals_endpoint(monkeypatch):
    sample_deals = [
        {"id": "1", "store": "føtex", "name": "Æg", "current_price": 20.0},
        {"id": "2", "store": "føtex", "name": "Havregryn", "current_price": 10.0},
    ]
    captured_modes = []

    def fake_analyze(mode: str = "fitness"):
        captured_modes.append(mode)
        return sample_deals

    monkeypatch.setattr(api.fotex_scraper, "analyze_fotex_deals", fake_analyze)

    response = client.get("/fotex_deals?mode=treats")
    assert response.status_code == 200
    assert captured_modes == ["treats"]
    assert response.json() == {"deals": sample_deals, "count": 2}


def test_rema_deals_endpoints(monkeypatch):
    sample_deals = [{"id": "98144", "store": "REMA 1000", "name": "Parboiled Ris", "current_price": 10.0}]
    monkeypatch.setattr(api.rema_scraper, "analyze_rema_deals", lambda mode="fitness": sample_deals)

    for path in ("/rema_deals?mode=fitness", "/rema1000_deals?mode=fitness"):
        response = client.get(path)
        assert response.status_code == 200
        assert response.json() == {"deals": sample_deals, "count": 1}
