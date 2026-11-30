
import time
import threading

class KVStore:
    def __init__(self):
        self.store = {}
        self.expirations = {}
        self.lock = threading.Lock()

    def set(self, key, value, ttl=None):
        with self.lock:
            self.store[key] = value
            if ttl:
                self.expirations[key] = time.time() + ttl
            else:
                self.expirations.pop(key, None)

    def get(self, key):
        with self.lock:
            self._check_expiration(key)
            return self.store.get(key)

    def delete(self, key):
        with self.lock:
            self.expirations.pop(key, None)
            return self.store.pop(key, None) is not None

    def exists(self, key):
        with self.lock:
            self._check_expiration(key)
            return key in self.store

    def _check_expiration(self, key):
        if key in self.expirations and self.expirations[key] < time.time():
            self.store.pop(key, None)
            self.expirations.pop(key, None)

    def flushdb(self):
        with self.lock:
            self.store.clear()
            self.expirations.clear()

    def incr(self, key):
        with self.lock:
            self._check_expiration(key)
            value = self.store.get(key)
            if value is None:
                self.store[key] = 1
                return 1
            try:
                int_value = int(value)
                self.store[key] = int_value + 1
                return int_value + 1
            except ValueError:
                raise ValueError("Value is not an integer")

    def decr(self, key):
        with self.lock:
            self._check_expiration(key)
            value = self.store.get(key)
            if value is None:
                self.store[key] = -1
                return -1
            try:
                int_value = int(value)
                self.store[key] = int_value - 1
                return int_value - 1
            except ValueError:
                raise ValueError("Value is not an integer")

    def mget(self, keys):
        with self.lock:
            return [self.get(key) for key in keys]

    def mset(self, key_value_pairs):
        with self.lock:
            for i in range(0, len(key_value_pairs), 2):
                key = key_value_pairs[i]
                value = key_value_pairs[i+1]
                self.set(key, value)

    def keys(self, pattern):
        import re
        with self.lock:
            # Convert glob-style pattern to regex
            regex_pattern = pattern.replace('.', r'\.').replace('*', '.*').replace('?', '.')
            compiled_pattern = re.compile(f"^{regex_pattern}$")
            matching_keys = [key for key in self.store if compiled_pattern.match(key)]
            return matching_keys

    def expire(self, key, seconds):
        with self.lock:
            if key in self.store:
                self.expirations[key] = time.time() + seconds
                return True
            return False

    def ttl(self, key):
        with self.lock:
            self._check_expiration(key)
            if key in self.expirations:
                remaining_ttl = int(self.expirations[key] - time.time())
                return remaining_ttl if remaining_ttl > 0 else -2 # -2 for expired but not yet cleaned up
            elif key in self.store:
                return -1 # Key exists but has no expire
            return -2 # Key does not exist
