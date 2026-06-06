import os
from diskcache import Cache
from app.core.config import settings

class TrainCacheManager:
    def __init__(self):
        # Automatically ensures the target directory exists within app/cache/
        os.makedirs(settings.CACHE_DIR, exist_ok=True)
        self.cache = Cache(settings.CACHE_DIR)
        
        # Volatility Tiers (in seconds)
        self.TTL_TIERS = {
            "high": 120,       # 2 Mins: Live running status
            "medium": 900,     # 15 Mins: Seat availability, PNR analytics
            "low": 604800,     # 7 Days: Static routes, cancellation policies
        }

    def get(self, key: str):
        """Retrieve cached value. Returns None if key has expired or is absent."""
        return self.cache.get(key)

    def set(self, key: str, value: dict, tier: str = "medium"):
        """Store structure with custom volatility window."""
        expire_time = self.TTL_TIERS.get(tier, 900)
        self.cache.set(key, value, expire=expire_time)
        return True

    def clear(self):
        self.cache.clear()

# Global instance accessible anywhere in the app
train_cache = TrainCacheManager()