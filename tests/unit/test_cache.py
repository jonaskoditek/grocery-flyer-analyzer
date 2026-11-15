from pathlib import Path
from unittest.mock import MagicMock

import pytest

from utils.cache import FirestoreCache, LocalCache, NoOpCache, build_cache_from_env


def test_noop_cache():
    cache = NoOpCache()
    cache.set("k", {"a": 1})
    assert cache.get("k") is None


def test_local_cache_roundtrip(tmp_path: Path):
    cache = LocalCache(cache_dir=tmp_path)
    payload = {"catalog_id": "abc", "deals": [{"name": "Skyr", "price": 12.0}]}

    assert cache.get("etilbudsavis_11deC") is None
    cache.set("etilbudsavis_11deC", payload)
    assert cache.get("etilbudsavis_11deC") == payload


def test_local_cache_fails_open_on_corrupt_json(tmp_path: Path):
    cache = LocalCache(cache_dir=tmp_path)
    (tmp_path / "bad_key.json").write_text("{not valid json", encoding="utf-8")

    assert cache.get("bad_key") is None


def test_firestore_cache_uses_l1_before_l2():
    mock_doc = MagicMock()
    mock_doc.exists = True
    mock_doc.to_dict.return_value = {"catalog_id": "cat1", "deals": [1, 2]}

    mock_doc_ref = MagicMock()
    mock_doc_ref.get.return_value = mock_doc

    mock_client = MagicMock()
    mock_client.collection.return_value.document.return_value = mock_doc_ref

    cache = FirestoreCache(collection_name="flyer_cache", l1_ttl_seconds=60.0, client=mock_client)

    assert cache.get("etilbudsavis_11deC") == {"catalog_id": "cat1", "deals": [1, 2]}
    assert mock_doc_ref.get.call_count == 1

    # Second read hits L1 (in-memory) with 0 extra Firestore reads
    assert cache.get("etilbudsavis_11deC") == {"catalog_id": "cat1", "deals": [1, 2]}
    assert mock_doc_ref.get.call_count == 1


def test_firestore_cache_l1_expires_and_refreshes_from_l2(monkeypatch):
    now = [100.0]
    monkeypatch.setattr("utils.cache.time.monotonic", lambda: now[0])

    mock_doc = MagicMock()
    mock_doc.exists = True
    mock_doc.to_dict.return_value = {"catalog_id": "cat2"}

    mock_doc_ref = MagicMock()
    mock_doc_ref.get.return_value = mock_doc

    mock_client = MagicMock()
    mock_client.collection.return_value.document.return_value = mock_doc_ref

    cache = FirestoreCache(l1_ttl_seconds=10.0, client=mock_client)
    cache.set("key1", {"catalog_id": "cat1"})

    now[0] = 105.0
    assert cache.get("key1") == {"catalog_id": "cat1"}
    assert mock_doc_ref.get.call_count == 0

    now[0] = 115.0
    assert cache.get("key1") == {"catalog_id": "cat2"}
    assert mock_doc_ref.get.call_count == 1


def test_firestore_cache_fails_open_on_errors():
    mock_doc_ref = MagicMock()
    mock_doc_ref.get.side_effect = RuntimeError("Firestore unavailable")
    mock_doc_ref.set.side_effect = RuntimeError("Firestore write failed")

    mock_client = MagicMock()
    mock_client.collection.return_value.document.return_value = mock_doc_ref

    cache = FirestoreCache(client=mock_client)
    assert cache.get("missing") is None

    cache.set("k", {"ok": True})
    assert cache.get("k") == {"ok": True}


def test_build_cache_from_env(monkeypatch):
    monkeypatch.delenv("CACHE_BACKEND", raising=False)
    assert isinstance(build_cache_from_env(), NoOpCache)

    monkeypatch.setenv("CACHE_BACKEND", "local")
    assert isinstance(build_cache_from_env(), LocalCache)

    monkeypatch.setenv("CACHE_BACKEND", "firestore")
    monkeypatch.setenv("FIRESTORE_COLLECTION", "custom_cache")
    fs_cache = build_cache_from_env()
    assert isinstance(fs_cache, FirestoreCache)
    assert fs_cache.collection_name == "custom_cache"

    monkeypatch.setenv("CACHE_BACKEND", "redis")
    with pytest.raises(ValueError, match="Unsupported CACHE_BACKEND"):
        build_cache_from_env()
