
from typing import Literal, Optional, Any
import os
from diskcache import Cache
from app.core.config import settings

CacheTier = Literal["high", "aviation_live", "medium", "low"]


class TravelCacheManager:
    def __init__(self):
        # Automatically ensures the target directory exists within app/cache/
        os.makedirs(settings.CACHE_DIR, exist_ok=True)
        self.cache = Cache(settings.CACHE_DIR)
        
        # Volatility Tiers (in seconds)
        self.TTL_TIERS: dict[str, int] = {
            "high": 120,           # 2 mins: Live train running status
            "aviation_live": 300,  # 5 mins: Live flight status (protects 100/mo quota)
            "medium": 900,         # 15 mins: General/semi-volatile lookups
            "low": 604800,         # 7 days: Static train routes, airport/airline codes
        }

    def get(self, key: str):
        """Retrieve cached value. Returns None if key has expired or is absent."""
        return self.cache.get(key)

    def set(self, key: str, value: Any, tier: CacheTier = "medium") -> bool:
        if tier not in self.TTL_TIERS:
            raise ValueError(f"Invalid cache tier: {tier}. Must be one of {list(self.TTL_TIERS)}")
        expire_time = self.TTL_TIERS[tier]
        self.cache.set(key, value, expire=expire_time)
        return True
    def delete(self, key: str) -> bool:
        return bool(self.cache.delete(key))

    def clear(self)-> None:
        self.cache.clear()

# Global instance accessible anywhere in the app
train_cache = TravelCacheManager()
travel_cache = train_cache