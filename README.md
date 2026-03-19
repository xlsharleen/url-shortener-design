# URL Shortener Optimization

## Overview

This project explores performance optimization of a URL shortener service under high concurrency.

In the original design, each redirect request synchronously updated the database to increment a click count. Under load, this led to severe contention on a hot row and significantly degraded system performance.

This project identifies the bottleneck and proposes a redesigned architecture to improve throughput and latency while maintaining correctness.

---

## Problem

The main issue was **write amplification on a hot key**.

- Every request triggers a database write
- All writes target the same row
- High contention under concurrency
- Increased latency and reduced throughput

---

## Solution

The core idea is to **decouple request handling from database writes** using Redis.

### Key changes:

- Replace per-request DB writes with Redis `INCR`
- Use Redis as an in-memory aggregation layer
- Introduce a background worker to batch updates
- Flush aggregated counts to DB every 5 seconds

This significantly reduces write pressure on the database.

---

## Architecture
      +---------+
      | Client  |
      +----+----+
           |
           v
    +------+------+
    |   Service   |
    +------+------+
           |
    +------+------+
    |   Redis     |  <-- INCR (atomic counter)
    +------+------+
           |
    (periodic flush)
           |
           v
  +--------+--------+
  | Background Worker|
  +--------+--------+
           |
           v
      +----+----+
      |   DB     |
      +---------+

      
### Flow

1. Client sends redirect request  
2. Service increments counter in Redis (`INCR`)  
3. Background worker aggregates and flushes to DB every 5 seconds  

---

## Why This Works

- **In-memory operations** are much faster than disk-based writes  
- Redis `INCR` is atomic, avoiding race conditions  
- Batching reduces write amplification  
- Request latency is decoupled from database performance  

---

## Trade-offs

### Eventual Consistency

- Click counts are not immediately persisted to DB  
- There is a short delay (flush interval)

### Failure Risk

- Data loss may occur if failure happens during flushing  
- For example: after removing Redis data but before DB commit  

---

## Improvements

### 1. Two-phase flush

- Rename key to a "processing" state  
- Delete only after successful DB commit  

### 2. Durable queue (Kafka)

- Replace Redis flush with message queue  
- Ensure no data loss  

### 3. Cache metadata

- Remove DB reads from request path  
- Enable fully in-memory serving  

---

## Performance Evaluation

Benchmark results show:

- ~30% improvement in throughput  
- ~20% reduction in average latency  

Remaining bottleneck:

- Database reads for expiration checks  

---

## Scalability

To handle higher traffic:

- Cache all metadata in Redis  
- Use Redis cluster to distribute load  
- Scale service horizontally  
- Shard database if needed  

Potential issue:

- Redis hot key → can be mitigated via sharding counters  

---

## Key Takeaways

- Identifying the real bottleneck is critical  
- Decoupling is a powerful optimization technique  
- Batching improves performance but introduces trade-offs  
- System design is about balancing performance, consistency, and reliability  

# Benchmark

This benchmark simulates concurrent redirect requests.

## Setup

- Local service running at localhost:8000
- Redis enabled for aggregation

## Method

- 50 threads
- 100 requests per thread

## Metrics

- Throughput (req/s)
- Average latency

## Result

After optimization:

- ~30% throughput improvement
- ~20% latency reduction

