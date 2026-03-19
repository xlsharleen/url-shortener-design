import time
import asyncio
from collections import Counter
import httpx

BASE_URL = "http://127.0.0.1:8000"
SHORT_CODE = "2"
REDIRECT_URL = f"{BASE_URL}/{SHORT_CODE}"
INFO_URL = f"{BASE_URL}/info/{SHORT_CODE}"

CONCURRENCY = 20
DURATION_SECONDS = 15
REQUEST_TIMEOUT = 10.0


async def fetch_click_count(client: httpx.AsyncClient) -> int:
    resp = await client.get(INFO_URL, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    data = resp.json()
    return int(data["click_count"])


async def worker(
    client: httpx.AsyncClient,
    stop_event: asyncio.Event,
    results: list,
) -> None:
    while not stop_event.is_set():
        start = time.perf_counter()
        try:
            resp = await client.get(
                REDIRECT_URL,
                follow_redirects=False,
                timeout=REQUEST_TIMEOUT,
            )
            elapsed = time.perf_counter() - start
            results.append((resp.status_code, elapsed, None))
        except Exception as e:
            elapsed = time.perf_counter() - start
            results.append(("ERR", elapsed, repr(e)))


def percentile(sorted_values: list[float], p: float) -> float:
    if not sorted_values:
        return 0.0
    idx = int(len(sorted_values) * p)
    idx = min(max(idx - 1, 0), len(sorted_values) - 1)
    return sorted_values[idx]


async def main():
    limits = httpx.Limits(
        max_connections=CONCURRENCY,
        max_keepalive_connections=CONCURRENCY,
    )

    async with httpx.AsyncClient(limits=limits) as client:
        before_count = await fetch_click_count(client)
        print(f"Before benchmark click_count: {before_count}")

        stop_event = asyncio.Event()
        results = []

        tasks = [
            asyncio.create_task(worker(client, stop_event, results))
            for _ in range(CONCURRENCY)
        ]

        start_time = time.perf_counter()
        await asyncio.sleep(DURATION_SECONDS)
        stop_event.set()
        await asyncio.gather(*tasks)
        total_time = time.perf_counter() - start_time

        right_after_count = await fetch_click_count(client)
        print(f"Right after benchmark click_count: {right_after_count}")

        print("Waiting 6 seconds for background flush...")
        await asyncio.sleep(6)

        after_flush_count = await fetch_click_count(client)
        print(f"After flush click_count: {after_flush_count}")

    total_requests = len(results)
    status_counter = Counter(code for code, _, _ in results)
    latencies = [elapsed for _, elapsed, _ in results]

    avg_latency = sum(latencies) / len(latencies) if latencies else 0.0
    latencies_sorted = sorted(latencies)
    p50_latency = percentile(latencies_sorted, 0.50)
    p95_latency = percentile(latencies_sorted, 0.95)
    p99_latency = percentile(latencies_sorted, 0.99)
    rps = total_requests / total_time if total_time > 0 else 0.0

    print()
    print("=== Benchmark Result ===")
    print(f"Duration: {DURATION_SECONDS}s")
    print(f"Concurrency: {CONCURRENCY}")
    print(f"Total requests: {total_requests}")
    print(f"Total time: {total_time:.4f}s")
    print(f"Requests/sec: {rps:.2f}")
    print(f"Avg latency: {avg_latency * 1000:.2f} ms")
    print(f"P50 latency: {p50_latency * 1000:.2f} ms")
    print(f"P95 latency: {p95_latency * 1000:.2f} ms")
    print(f"P99 latency: {p99_latency * 1000:.2f} ms")
    print("Status counts:", dict(status_counter))

    errors = [err for code, _, err in results if code == "ERR" and err is not None]
    if errors:
        print("Sample error:", errors[0])

    print()
    print("=== Click Count Verification ===")
    expected_increase = total_requests - status_counter.get("ERR", 0)
    actual_increase_right_after = right_after_count - before_count
    actual_increase_after_flush = after_flush_count - before_count

    print(f"Expected increase (non-ERR requests): {expected_increase}")
    print(f"Actual increase right after benchmark: {actual_increase_right_after}")
    print(f"Actual increase after flush: {actual_increase_after_flush}")

    if actual_increase_after_flush == expected_increase:
        print("Flush verification: PASS")
    else:
        print("Flush verification: FAIL")


if __name__ == "__main__":
    asyncio.run(main())