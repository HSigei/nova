
import time
import httpx
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import StreamingResponse
import uvicorn
import asyncio

from edgecore.cache.cache_engine import CachingEngine
from edgecore.security.security_engine import SecurityEngine
from edgecore.analytics.analytics_engine import AnalyticsEngine
from edgecore.proxy.load_balancer import LoadBalancer

app = FastAPI(title="EDGECORE API Gateway & Reverse Proxy")

# Global Engines
cache_engine = CachingEngine(max_size=2000, default_ttl=60)
security_engine = SecurityEngine()
analytics_engine = AnalyticsEngine()
load_balancer = LoadBalancer(strategy="round_robin", health_check_interval=3)

# Initial default backends
load_balancer.add_backend("http://127.0.0.1:8001", weight=1, backend_id="backend-8001")
load_balancer.add_backend("http://127.0.0.1:8002", weight=2, backend_id="backend-8002")
load_balancer.add_backend("http://127.0.0.1:8003", weight=1, backend_id="backend-8003")

# HTTP Client for proxying
client = httpx.AsyncClient(timeout=10.0, follow_redirects=False)

@app.middleware("http")
async def gateway_middleware(request: Request, call_next):
    # Skip proxying for admin / metrics / health
    path = request.url.path
    if path.startswith("/admin") or path.startswith("/metrics") or path.startswith("/health"):
        return await call_next(request)

    start_time = time.time()
    client_ip = request.client.host if request.client else "127.0.0.1"
    headers = dict(request.headers)
    
    # 1. Security Check
    content_length = int(headers.get("content-length", 0))
    allowed, status_code, msg = security_engine.validate_request(client_ip, headers, content_length)
    if not allowed:
        return Response(content=f'{{"error": "{msg}"}}', status_code=status_code, media_type="application/json")

    # 2. Check Caching for GET
    if request.method == "GET":
        cached = cache_engine.get(request.method, str(request.url), headers)
        if cached:
            latency = time.time() - start_time
            analytics_engine.record_request("cache", latency, cached["status_code"])
            return Response(content=cached["body"], status_code=cached["status_code"], headers=cached["headers"])

    # 3. Load Balancing & Backend Selection with Failover Retries
    max_retries = 3
    backend = None
    resp = None
    last_error = None
    
    for attempt in range(max_retries):
        try:
            backend = load_balancer.select_backend()
            backend.active_connections += 1
            analytics_engine.connection_opened()
            
            target_url = f"{backend.url.rstrip('/')}{path}"
            if request.url.query:
                target_url += f"?{request.url.query}"

            # Forward headers (strip hop-by-hop)
            forward_headers = {k: v for k, v in headers.items() if k not in ["host", "content-length"]}
            forward_headers["X-Forwarded-For"] = client_ip
            forward_headers["X-Gateway"] = "EDGECORE"

            body = await request.body()
            
            resp = await client.request(
                method=request.method,
                url=target_url,
                headers=forward_headers,
                content=body,
                cookies=request.cookies
            )
            
            backend.active_connections -= 1
            analytics_engine.connection_closed()
            
            # If backend returned 5xx, mark unhealthy and retry with another backend
            if resp.status_code >= 500:
                backend.failures += 1
                if backend.failures >= 2:
                    backend.healthy = False
                continue
            
            break
        except Exception as e:
            if backend:
                backend.active_connections -= 1
                analytics_engine.connection_closed()
                backend.failures += 1
                if backend.failures >= 2:
                    backend.healthy = False
            last_error = str(e)
            continue

    if resp is None:
        return Response(content=f'{{ "error": "Gateway Error: All backends failed", "details": "{last_error}" }}', status_code=502, media_type="application/json")

    latency = time.time() - start_time
    backend_id = backend.backend_id if backend else "unknown"
    analytics_engine.record_request(backend_id, latency, resp.status_code)

    resp_content = resp.content
    resp_headers = dict(resp.headers)
    resp_headers.pop("content-length", None)
    resp_headers["X-Edgecore-Backend"] = backend_id

    # 4. Save to Cache if GET and successful
    if request.method == "GET" and resp.status_code < 400:
        cache_engine.set(request.method, str(request.url), resp.status_code, resp_headers, resp_content)

    return Response(content=resp_content, status_code=resp.status_code, headers=resp_headers)

@app.get("/health")
def gateway_health():
    return {"status": "healthy", "gateway": "EDGECORE"}

@app.get("/metrics")
def gateway_metrics():
    cache_stats = cache_engine.get_stats()
    backend_health = load_balancer.get_health_status()
    return analytics_engine.get_metrics(cache_stats, backend_health)
