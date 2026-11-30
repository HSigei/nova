
import time
from collections import OrderedDict
import hashlib
import json

class CacheEntry:
    def __init__(self, status_code, headers, body, ttl, expires_at, etag):
        self.status_code = status_code
        self.headers = headers
        self.body = body
        self.ttl = ttl
        self.expires_at = expires_at
        self.etag = etag
        self.created_at = time.time()

class CachingEngine:
    def __init__(self, max_size=1000, default_ttl=60):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self.cache = OrderedDict()
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def _generate_key(self, method, url, headers=None):
        # Ignore certain headers for caching key unless needed
        key_str = f"{method}:{url}"
        return hashlib.md5(key_str.encode()).hexdigest()

    def get(self, method, url, req_headers=None):
        if method != "GET":
            return None
        
        key = self._generate_key(method, url)
        if key not in self.cache:
            self.misses += 1
            return None

        entry = self.cache[key]
        
        # Check expiration
        if time.time() > entry.expires_at:
            del self.cache[key]
            self.misses += 1
            return None

        # Check Conditional Requests (If-None-Match)
        if req_headers and "if-none-match" in req_headers:
            if req_headers["if-none-match"] == entry.etag:
                self.hits += 1
                return {
                    "status_code": 304,
                    "headers": {"ETag": entry.etag, "X-Cache": "HIT-304"},
                    "body": b""
                }

        # Move to end for LRU
        self.cache.move_to_end(key)
        self.hits += 1
        
        res_headers = dict(entry.headers)
        res_headers["X-Cache"] = "HIT"
        res_headers["ETag"] = entry.etag
        
        return {
            "status_code": entry.status_code,
            "headers": res_headers,
            "body": entry.body
        }

    def set(self, method, url, status_code, headers, body, ttl=None):
        if method != "GET":
            return
        
        # Do not cache error responses
        if status_code >= 400:
            return

        # Check Cache-Control header if present
        cache_control = headers.get("cache-control", "")
        if "no-store" in cache_control or "no-cache" in cache_control:
            return

        if ttl is None:
            ttl = self.default_ttl
            # parse max-age if present
            for directive in cache_control.split(","):
                if "max-age=" in directive:
                    try:
                        ttl = int(directive.split("=")[1].strip())
                    except:
                        pass

        key = self._generate_key(method, url)
        etag = hashlib.md5(body).hexdigest()
        expires_at = time.time() + ttl

        entry = CacheEntry(status_code, headers, body, ttl, expires_at, etag)

        if key in self.cache:
            self.cache.move_to_end(key)
        else:
            if len(self.cache) >= self.max_size:
                # Evict oldest (LRU)
                self.cache.popitem(last=False)
                self.evictions += 1

        self.cache[key] = entry

    def invalidate(self, url=None):
        if url:
            key = self._generate_key("GET", url)
            if key in self.cache:
                del self.cache[key]
                return True
            return False
        else:
            self.cache.clear()
            return True

    def get_stats(self):
        total = self.hits + self.misses
        hit_ratio = (self.hits / total) if total > 0 else 0.0
        return {
            "hits": self.hits,
            "misses": self.misses,
            "hit_ratio": round(hit_ratio, 4),
            "evictions": self.evictions,
            "current_size": len(self.cache),
            "max_size": self.max_size
        }
