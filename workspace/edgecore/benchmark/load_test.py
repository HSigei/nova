
import asyncio
import httpx
import time
import statistics

async def fetch(client, url, results):
    start = time.time()
    try:
        resp = await client.get(url)
        latency = (time.time() - start) * 1000
        results.append({"status": resp.status_code, "latency": latency, "error": None})
    except Exception as e:
        latency = (time.time() - start) * 1000
        results.append({"status": 0, "latency": latency, "error": str(e)})

async def run_load_test(total_requests=1000, concurrency=50):
    url = "http://127.0.0.1:8080/benchmark-test"
    print(f"Starting load test: {total_requests} requests with concurrency {concurrency} against {url}...")
    
    results = []
    connector = httpx.AsyncClient(limits=httpx.Limits(max_keepalive_connections=concurrency, max_connections=concurrency))
    
    start_time = time.time()
    
    semaphore = asyncio.Semaphore(concurrency)
    
    async def bound_fetch():
        async with semaphore:
            await fetch(connector, url, results)

    tasks = [bound_fetch() for _ in range(total_requests)]
    await asyncio.gather(*tasks)
    await connector.aclose()
    
    total_time = time.time() - start_time
    
    successful = [r for r in results if r["status"] == 200]
    errors = [r for r in results if r["status"] != 200]
    latencies = [r["latency"] for r in successful]
    
    rps = total_requests / total_time if total_time > 0 else 0
    avg_lat = statistics.mean(latencies) if latencies else 0
    p50 = statistics.median(latencies) if latencies else 0
    p95 = statistics.quantiles(latencies, n=20)[18] if len(latencies) >= 20 else (max(latencies) if latencies else 0)
    p99 = statistics.quantiles(latencies, n=100)[98] if len(latencies) >= 100 else (max(latencies) if latencies else 0)
    
    print("\n=== EDGECORE LOAD TEST REPORT ===")
    print(f"Total Requests:     {total_requests}")
    print(f"Concurrency:        {concurrency}")
    print(f"Total Time:         {total_time:.2f}s")
    print(f"Requests/Sec (RPS): {rps:.2f}")
    print(f"Successful:         {len(successful)}")
    print(f"Errors:             {len(errors)}")
    print(f"Average Latency:    {avg_lat:.2f} ms")
    print(f"P50 Latency:        {p50:.2f} ms")
    print(f"P95 Latency:        {p95:.2f} ms")
    print(f"P99 Latency:        {p99:.2f} ms")
    print("==================================\n")

if __name__ == "__main__":
    asyncio.run(run_load_test(total_requests=1000, concurrency=50))
