from functools import lru_cache

from services.api.app.config import settings
from services.api.app.store import HybridStore, InMemoryStore, MarketStore


@lru_cache(maxsize=1)
def get_store() -> MarketStore:
    backend = settings.store_backend.strip().lower()
    if backend == "hybrid":
        return HybridStore(settings)
    return InMemoryStore()
