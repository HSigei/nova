
import time
import threading
from collections import deque
import numpy as np

class AnalyticsEngine:
    def __init__(self, history_size=10000):
        self.lock = threading.Lock()
        self.total_requests = 0
        self.total_errors = 0
        self.latencies = deque(maxlen=history_size)
        self.request_timestamps = deque(maxlen=history_size)
        self.status_codes = {}
        self.traffic_distribution = {}
        self.active_connections = 0
        self.start_time = time.time()

    def record_request(self, backend_id, latency, status_code):
        with self.lock:
            now = time.time()
            self.total_requests += 1
            if status_code >= 400:
                self.total_errors += 1
            self.latencies.append(latency)
            self.request_timestamps.append(now)
            
            self.status_codes[status_code] = self.status_codes.get(status_code, 0) + 1
            self.traffic_distribution[backend_id] = self.traffic_distribution.get(backend_id, 0) + 1

    def connection_opened(self):
        with self.lock:
            self.active_connections += 1

    def connection_closed(self):
        with self.lock:
            self.active_connections = max(0, self.active_connections - 1)

    def get_metrics(self, cache_stats=None, backend_health=None):
        with self.lock:
            now = time.time()
            # Calculate requests per second over last 10 seconds
            recent_requests = [t for t in self.request_timestamps if now - t <= 10.0]
            rps = len(recent_requests) / 10.0 if len(recent_requests) > 0 else 0.0

            lats = list(self.latencies)
            avg_latency = float(np.mean(lats)) * 1000 if lats else 0.0
            p50 = float(np.percentile(lats, 50)) * 1000 if lats else 0.0
            p95 = float(np.percentile(lats, 95)) * 1000 if lats else 0.0
            p99 = float(np.percentile(lats, 99)) * 1000 if lats else 0.0

            error_rate = (self.total_errors / self.total_requests) if self.total_requests > 0 else 0.0

            cache_hit_ratio = cache_stats["hit_ratio"] if cache_stats else 0.0

            return {
                "total_requests": self.total_requests,
                "total_errors": self.total_errors,
                "error_rate": round(error_rate, 4),
                "requests_per_second": round(rps, 2),
                "average_latency_ms": round(avg_latency, 2),
                "p50_latency_ms": round(p50, 2),
                "p95_latency_ms": round(p95, 2),
                "p99_latency_ms": round(p99, 2),
                "active_connections": self.active_connections,
                "cache_hit_ratio": cache_hit_ratio,
                "cache_stats": cache_stats or {},
                "status_codes": self.status_codes,
                "traffic_distribution": self.traffic_distribution,
                "backend_health": backend_health or {},
                "uptime_seconds": round(now - self.start_time, 2)
            }
