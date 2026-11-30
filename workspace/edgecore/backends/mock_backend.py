
import asyncio
import random
import time
from fastapi import FastAPI, Request, Response
import uvicorn

app = FastAPI()

BACKEND_ID = "backend-1"
FAIL_MODE = "healthy" # healthy, error500, slow, unstable
LATENCY = 0.05

@app.middleware("http")
async def simulate_conditions(request: Request, call_next):
    global FAIL_MODE, LATENCY
    start_time = time.time()
    
    if FAIL_MODE == "slow" or FAIL_MODE == "unstable":
        await asyncio.sleep(random.uniform(0.5, 1.5))
    elif LATENCY > 0:
        await asyncio.sleep(LATENCY)
        
    if FAIL_MODE == "error500":
        return Response(content=f'{{"error": "Internal Server Error from {{BACKEND_ID}}"}}', status_code=500, media_type="application/json")
    elif FAIL_MODE == "unstable" and random.random() < 0.4:
        return Response(content=f'{{"error": "Unstable Gateway Error from {{BACKEND_ID}}"}}', status_code=502, media_type="application/json")
        
    response = await call_next(request)
    response.headers["X-Backend-ID"] = BACKEND_ID
    return response

@app.get("/")
@app.get("/{path:path}")
async def handle_request(request: Request, path: str = ""):
    return {
        "status": "success",
        "backend": BACKEND_ID,
        "path": f"/{path}",
        "method": request.method,
        "query": str(request.query_params),
        "timestamp": time.time()
    }

@app.post("/control")
async def control_backend(request: Request):
    global FAIL_MODE, LATENCY
    data = await request.json()
    if "mode" in data:
        FAIL_MODE = data["mode"]
    if "latency" in data:
        LATENCY = float(data["latency"])
    return {"backend": BACKEND_ID, "mode": FAIL_MODE, "latency": LATENCY}

@app.get("/health")
async def health():
    if FAIL_MODE == "error500":
        return Response(content="Unhealthy", status_code=500)
    return {"status": "healthy", "backend": BACKEND_ID, "mode": FAIL_MODE}

if __name__ == "__main__":
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8001
    BACKEND_ID = f"backend-{port}"
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
