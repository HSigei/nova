
from fastapi import FastAPI, APIRouter, WebSocket, WebSocketDisconnect, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict
import asyncio
import json

from edgecore.proxy.gateway import load_balancer, cache_engine, security_engine, analytics_engine

admin_router = APIRouter(prefix="/admin", tags=["Admin API"])

class BackendRegisterRequest(BaseModel):
    url: str
    weight: int = 1
    backend_id: Optional[str] = None

class StrategyRequest(BaseModel):
    strategy: str # round_robin, weighted_round_robin, least_connections, random

class SecurityConfigRequest(BaseModel):
    rate_limit_rpm: Optional[int] = None
    ip_allowlist: Optional[List[str]] = None
    ip_denylist: Optional[List[str]] = None

@admin_router.post("/backends")
def register_backend(req: BackendRegisterRequest):
    load_balancer.add_backend(req.url, req.weight, req.backend_id)
    return {"status": "success", "message": f"Backend {req.url} registered successfully"}

@admin_router.delete("/backends")
def remove_backend(url: str):
    load_balancer.remove_backend(url)
    return {"status": "success", "message": f"Backend {url} removed successfully"}

@admin_router.get("/backends/health")
def get_backends_health():
    return load_balancer.get_health_status()

@admin_router.post("/strategy")
def set_load_balancing_strategy(req: StrategyRequest):
    if req.strategy not in ["round_robin", "weighted_round_robin", "least_connections", "random"]:
        raise HTTPException(status_code=400, detail="Invalid load balancing strategy")
    load_balancer.set_strategy(req.strategy)
    return {"status": "success", "strategy": req.strategy}

@admin_router.post("/cache/invalidate")
def invalidate_cache(url: Optional[str] = None):
    success = cache_engine.invalidate(url)
    return {"status": "success", "invalidated": success}

@admin_router.post("/security/config")
def update_security_config(req: SecurityConfigRequest):
    updates = req.dict(exclude_unset=True)
    security_engine.update_config(updates)
    return {"status": "success", "config": security_engine.config}

@admin_router.get("/metrics")
def get_metrics():
    cache_stats = cache_engine.get_stats()
    backend_health = load_balancer.get_health_status()
    return analytics_engine.get_metrics(cache_stats, backend_health)

# WebSocket for Real-time Analytics Dashboard
@admin_router.websocket("/ws/analytics")
async def websocket_analytics(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            cache_stats = cache_engine.get_stats()
            backend_health = load_balancer.get_health_status()
            metrics = analytics_engine.get_metrics(cache_stats, backend_health)
            await websocket.send_json(metrics)
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        pass
