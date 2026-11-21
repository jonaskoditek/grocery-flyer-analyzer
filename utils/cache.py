import json
import logging
import os
import time
from pathlib import Path
from typing import Any
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)



class CacheBackend(ABC):
    @abstractmethod
    def get(self, key: str) -> dict[str, Any] | None: ...
    @abstractmethod
    def set(self, key: str, value: dict[str, Any]) -> None: ...



class NoOpCache(CacheBackend):
    """Disables caching (default when CACHE_BACKEND is unset or 'none')."""

    def get(self, key: str) -> dict[str, Any] | None:
        return None

    def set(self, key: str, value: dict[str, Any]) -> None:
        pass



class LocalCache(CacheBackend):
    """Stores cached JSON files locally in .cache/ for development."""

    def __init__(self, cache_dir: str | Path = ".cache") -> None:
        self.cache_dir = Path(cache_dir)

    def get(self, key: str) -> dict[str, Any] | None:
        path = self.cache_dir / f"{key}.json"
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning("LocalCache read failed for '%s': %s", key, exc)
            return None

    def set(self, key: str, value: dict[str, Any]) -> None:
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            path = self.cache_dir / f"{key}.json"
            path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as exc:
            logger.warning("LocalCache write failed for '%s': %s", key, exc)



class FirestoreCache(CacheBackend):
    """Fail-open Firestore cache with a short in-memory L1 dict."""

    def __init__(
        self,
        collection_name: str = "flyer_cache",
        l1_ttl_seconds: float = 300.0,
        client: Any | None = None,
    ) -> None:
        self.collection_name = collection_name
        self.l1_ttl_seconds = l1_ttl_seconds
        self._client = client
        self._l1: dict[str, tuple[float, dict[str, Any]]] = {}

    def _collection(self) -> Any:
        if self._client is None:
            from google.cloud import firestore

            self._client = firestore.Client()
        return self._client.collection(self.collection_name)

    def get(self, key: str) -> dict[str, Any] | None:
        entry = self._l1.get(key)
        if entry and (time.monotonic() - entry[0]) < self.l1_ttl_seconds:
            return entry[1]

        try:
            doc = self._collection().document(key).get()
            if not doc.exists:
                return None
            data = doc.to_dict()
            self._l1[key] = (time.monotonic(), data)
            return data
        except Exception as exc:
            logger.warning("FirestoreCache read failed for '%s': %s", key, exc)
            return None

    def set(self, key: str, value: dict[str, Any]) -> None:
        self._l1[key] = (time.monotonic(), value)
        try:
            self._collection().document(key).set(value)
        except Exception as exc:
            logger.warning("FirestoreCache write failed for '%s': %s", key, exc)


def build_cache_from_env() -> CacheBackend:
    """Return cache backend based on CACHE_BACKEND ('none', 'local', or 'firestore')."""
    backend = os.getenv("CACHE_BACKEND", "none").strip().lower()

    if backend in ("", "none"):
        return NoOpCache()
    if backend == "local":
        return LocalCache()
    if backend == "firestore":
        return FirestoreCache(collection_name=os.getenv("FIRESTORE_COLLECTION", "flyer_cache"))

    raise ValueError(f"Unsupported CACHE_BACKEND: {backend!r}. Use 'none', 'local', or 'firestore'.")
