
import time
import random
import threading
import httpx

class BackendNode:
    def __init__(self, url, weight=1, backend_id=None):
        self.url = url
        self.weight = weight
        self.backend_id = backend_id or url
        self.healthy = True
        self.active_connections = 0
        self.failures = 0
        self.successes = 0

class LoadBalancer:
    def __init__(self, strategy="round_robin", health_check_interval=5):
        self.strategy = strategy
        self.health_check_interval = health_check_interval
        self.backends = []
        self.lock = threading.Lock()
        self.rr_index = 0
        self.running = True
        self.health_thread = threading.Thread(target=self._health_check_loop, daemon=True)
        self.health_thread.start()

    def add_backend(self, url, weight=1, backend_id=None):
        with self.lock:
            node = BackendNode(url, weight, backend_id)
            self.backends.append(node)

    def remove_backend(self, url):
        with self.lock:
            self.backends = [b for b in self.backends if b.url != url]

    def set_strategy(self, strategy):
        with self.lock:
            self.strategy = strategy

    def get_healthy_backends(self):
        return [b for b in self.backends if b.healthy]

    def select_backend(self):
        with self.lock:
            healthy = self.get_healthy_backends()
            if not healthy:
                # Fallback to all if none healthy
                healthy = self.backends
            if not healthy:
                raise Exception("No backends available")

            if self.strategy == "round_robin":
                node = healthy[self.rr_index % len(healthy)]
                self.rr_index = (self.rr_index + 1) % len(healthy)
                return node

            elif self.strategy == "weighted_round_robin":
                # Expand based on weights
                weighted_list = []
                for b in healthy:
                    weighted_list.extend([b] * b.weight)
                node = weighted_list[self.rr_index % len(weighted_list)]
                self.rr_index = (self.rr_index + 1) % len(weighted_list)
                return node

            elif self.strategy == "least_connections":
                # Backend with minimum active connections
                node = min(healthy, key=lambda b: b.active_connections)
                return node

            elif self.strategy == "random":
                return random.choice(healthy)

            else:
                # Default Round Robin
                node = healthy[self.rr_index % len(healthy)]
                self.rr_index = (self.rr_index + 1) % len(healthy)
                return node

    def _health_check_loop(self):
        while self.running:
            time.sleep(self.health_check_interval)
            with self.lock:
                backends_snapshot = list(self.backends)

            for backend in backends_snapshot:
                try:
                    # check health endpoint
                    health_url = f"{backend.url.rstrip('/')}/health"
                    with httpx.Client(timeout=2.0) as client:
                        resp = client.get(health_url)
                        if resp.status_code == 200:
                            backend.failures = 0
                            backend.successes += 1
                            if not backend.healthy and backend.successes >= 2:
                                backend.healthy = True
                        else:
                            self._mark_unhealthy(backend)
                except Exception:
                    self._mark_unhealthy(backend)

    def _mark_unhealthy(self, backend):
        backend.successes = 0
        backend.failures += 1
        if backend.failures >= 2 and backend.healthy:
            backend.healthy = False

    def get_health_status(self):
        with self.lock:
            status = {}
            for b in self.backends:
                status[b.backend_id] = {
                    "url": b.url,
                    "healthy": b.healthy,
                    "active_connections": b.active_connections,
                    "weight": b.weight,
                    "failures": b.failures
                }
            return status

    def stop(self):
        self.running = False
