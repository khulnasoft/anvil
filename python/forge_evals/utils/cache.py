"""Caching utilities."""

import hashlib
import json
from pathlib import Path
from typing import Dict, Any, Optional
import pickle


class CacheManager:
    """Simple file-based cache manager."""
    
    def __init__(self, cache_dir: Union[str, Path] = "./cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        cache_file = self._get_cache_file(key)
        
        if not cache_file.exists():
            return None
        
        try:
            with open(cache_file, 'rb') as f:
                return pickle.load(f)
        except Exception:
            # Corrupted cache file, remove it
            cache_file.unlink(missing_ok=True)
            return None
    
    def set(self, key: str, value: Any) -> None:
        """Set value in cache."""
        cache_file = self._get_cache_file(key)
        
        try:
            with open(cache_file, 'wb') as f:
                pickle.dump(value, f)
        except Exception:
            # Failed to write to cache, ignore
            pass
    
    def delete(self, key: str) -> None:
        """Delete value from cache."""
        cache_file = self._get_cache_file(key)
        cache_file.unlink(missing_ok=True)
    
    def clear(self) -> None:
        """Clear all cache."""
        for cache_file in self.cache_dir.glob("*.cache"):
            cache_file.unlink(missing_ok=True)
    
    def _get_cache_file(self, key: str) -> Path:
        """Get cache file path for key."""
        # Hash the key to create a safe filename
        key_hash = hashlib.md5(key.encode()).hexdigest()
        return self.cache_dir / f"{key_hash}.cache"
    
    @staticmethod
    def create_key(*args, **kwargs) -> str:
        """Create cache key from arguments."""
        key_data = {
            "args": args,
            "kwargs": kwargs
        }
        return json.dumps(key_data, sort_keys=True, default=str)
