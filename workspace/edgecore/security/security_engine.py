
import time
from collections import defaultdict, deque

class TokenBucket:
    def __init__(self, capacity, refill_rate):
        self.capacity = float(capacity)
        self.tokens = float(capacity)
        self.refill_rate = float(refill_rate) # tokens per second
        self.last_refill = time.time()

    def consume(self, tokens=1.0):
        now = time.time()
        elapsed = now - self.last_refill
        self.last_refill = now
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
        
        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        return False

class SecurityEngine:
    def __init__(self, config=None):
        self.config = config or {
            "api_keys": {"admin-key-123": "admin", "client-key-456": "standard"},
            "ip_allowlist": [],
            "ip_denylist": [],
            "rate_limit_enabled": True,
            "rate_limit_rpm": 120, # 120 req per minute -> 2 tokens/sec
            "max_request_size": 10 * 1024 * 1024, # 10 MB
            "block_malformed": True
        }
        self.buckets = defaultdict(lambda: TokenBucket(capacity=self.config["rate_limit_rpm"], refill_rate=self.config["rate_limit_rpm"]/60.0))

    def validate_request(self, client_ip, headers, content_length=0):
        # 1. IP Denylist
        if client_ip in self.config.get("ip_denylist", []):
            return False, 403, "IP Address Denylisted"

        # 2. IP Allowlists (if configured)
        allowlist = self.config.get("ip_allowlist", [])
        if allowlist and client_ip not in allowlist:
            return False, 403, "IP Address Not Allowed"

        # 3. Request Size Limit
        if content_length > self.config.get("max_request_size", 10*1024*1024):
            return False, 413, "Request Payload Too Large"

        # 4. API Key Validation (if endpoint requires it, or check header)
        api_key = headers.get("x-api-key")
        if api_key:
            if api_key not in self.config["api_keys"]:
                return False, 401, "Invalid API Key"

        # 5. Rate Limiting
        if self.config.get("rate_limit_enabled", True):
            identifier = api_key if api_key else client_ip
            bucket = self.buckets[identifier]
            if not bucket.consume(1.0):
                return False, 429, "Rate Limit Exceeded"

        return True, 200, "OK"

    def update_config(self, new_config):
        self.config.update(new_config)
        if "rate_limit_rpm" in new_config:
            rpm = new_config["rate_limit_rpm"]
            rate = rpm / 60.0
            for bucket in self.buckets.values():
                bucket.capacity = float(rpm)
                bucket.refill_rate = float(rate)
