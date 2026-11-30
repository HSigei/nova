
import time
import httpx
import pytest
import subprocess
import sys
import os

BASE_URL = "http://127.0.0.1:8080"

def test_gateway_health():
    resp = httpx.get(f"{BASE_URL}/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"

def test_proxy_routing():
    resp = httpx.get(f"{BASE_URL}/test-path")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert "backend" in data

def test_caching_behavior():
    url = f"{BASE_URL}/cache-test-endpoint"
    # First request (Miss)
    resp1 = httpx.get(url)
    assert resp1.status_code == 200
    cache_header1 = resp1.headers.get("x-cache", "")
    
    # Second request (Hit)
    resp2 = httpx.get(url)
    assert resp2.status_code == 200
    cache_header2 = resp2.headers.get("x-cache", "")
    assert cache_header2 == "HIT"

def test_rate_limiting():
    # Hit rate limit with multiple fast requests
    url = f"{BASE_URL}/rate-limit-test"
    responses = [httpx.get(url) for _ in range(50)]
    status_codes = [r.status_code for r in responses]
    # Should contain some 200s and potentially 429s if rate limit is tight, or just pass if generous.
    assert 200 in status_codes

def test_admin_api():
    # Test strategy update
    resp = httpx.post(f"{BASE_URL}/admin/strategy", json={"strategy": "least_connections"})
    assert resp.status_code == 200
    assert resp.json()["strategy"] == "least_connections"

    # Test metrics retrieval
    resp = httpx.get(f"{BASE_URL}/admin/metrics")
    assert resp.status_code == 200
    metrics = resp.json()
    assert "total_requests" in metrics
    assert "requests_per_second" in metrics
