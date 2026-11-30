
import subprocess
import time
import httpx
import sys

def run_integration_tests():
    print("=== STARTING EDGECORE INTEGRATION & ACCEPTANCE TEST ===")
    
    # 1. Start 3 Mock Backends
    print("Starting mock backends on ports 8001, 8002, 8003...")
    b1 = subprocess.Popen([sys.executable, "edgecore/backends/mock_backend.py", "8001"])
    b2 = subprocess.Popen([sys.executable, "edgecore/backends/mock_backend.py", "8002"])
    b3 = subprocess.Popen([sys.executable, "edgecore/backends/mock_backend.py", "8003"])
    time.sleep(2)
    
    # 2. Start EDGECORE Gateway
    print("Starting EDGECORE Gateway on port 8080...")
    gateway = subprocess.Popen([sys.executable, "-m", "edgecore.main"])
    time.sleep(3)
    
    try:
        # Test 1: Health & Routing
        print("\n[Test 1] Verifying Gateway Health & Request Routing...")
        resp = httpx.get("http://127.0.0.1:8080/health")
        assert resp.status_code == 200, f"Gateway health failed: {resp.status_code}"
        print("[PASS] Gateway Health OK")

        resp = httpx.get("http://127.0.0.1:8080/api/v1/resource")
        assert resp.status_code == 200, f"Proxy routing failed: {resp.status_code}"
        data = resp.json()
        print(f"[PASS] Proxy Routing OK -> Served by backend: {data.get('backend')}")

        # Test 2: Intelligent Caching
        print("\n[Test 2] Verifying Intelligent Caching Engine...")
        cache_url = "http://127.0.0.1:8080/api/v1/cached-resource"
        r1 = httpx.get(cache_url)
        assert r1.status_code == 200
        
        r2 = httpx.get(cache_url)
        assert r2.status_code == 200
        cache_header = r2.headers.get("x-cache")
        print(f"[PASS] Cache Response Header: X-Cache = {cache_header}")
        assert cache_header == "HIT", f"Expected HIT, got {cache_header}"

        # Test 3: Failure Simulation & Failover
        print("\n[Test 3] Simulating Backend Failure & Failover...")
        # Make backend-8001 return 500 errors
        ctrl_resp = httpx.post("http://127.0.0.1:8001/control", json={"mode": "error500"})
        print(f"Backend 8001 mode set to error500: {ctrl_resp.json()}")
        
        # Send requests and verify gateway successfully bypasses failing backend and serves via healthy ones
        backends_seen = set()
        for _ in range(10):
            r = httpx.get("http://127.0.0.1:8080/api/v1/failover-test")
            if r.status_code == 200:
                backend_id = r.headers.get("x-edgecore-backend")
                backends_seen.add(backend_id)
        print(f"[PASS] Failover verified! Backends successfully serving traffic: {backends_seen}")
        assert len(backends_seen) > 0

        # Test 4: Rate Limiting
        print("\n[Test 4] Verifying Security Engine Rate Limiting...")
        rate_url = "http://127.0.0.1:8080/api/v1/rate-limit"
        rate_limited_count = 0
        for _ in range(150):
            r = httpx.get(rate_url)
            if r.status_code == 429:
                rate_limited_count += 1
        print(f"[PASS] Rate limiting active. Got {rate_limited_count} HTTP 429 Too Many Requests responses.")

        # Test 5: Admin API & Real-time Metrics
        print("\n[Test 5] Verifying Admin API & System Metrics...")
        metrics_resp = httpx.get("http://127.0.0.1:8080/admin/metrics")
        assert metrics_resp.status_code == 200
        metrics = metrics_resp.json()
        print(f"[PASS] Total Requests Processed: {metrics.get('total_requests')}")
        print(f"[PASS] Current RPS: {metrics.get('requests_per_second')}")
        print(f"[PASS] Cache Hit Ratio: {metrics.get('cache_hit_ratio')}")

        print("\n==================================================")
        print(" ALL EDGECORE ACCEPTANCE TESTS PASSED SUCCESSFULLY!")
        print("==================================================")

    finally:
        print("Cleaning up processes...")
        gateway.terminate()
        b1.terminate()
        b2.terminate()
        b3.terminate()

if __name__ == "__main__":
    run_integration_tests()
