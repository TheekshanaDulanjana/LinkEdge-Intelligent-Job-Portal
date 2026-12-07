# ATS scoring load test

Endpoint: `POST /api/v1/ats/analyze-candidate` - 8 s per level. SLO: p95 <= 500 ms, errors <= 1.0%.

| Concurrency | Requests | RPS | p50 ms | p95 ms | p99 ms | Max ms | Errors % | SLO |
|---|---|---|---|---|---|---|---|---|
| 1 | 510 | 63.7 | 11.4 | 16.9 | 22.1 | 2061.4 | 0.0 | PASS |
| 5 | 570 | 70.9 | 52.5 | 74.8 | 97.1 | 2071.5 | 0.0 | PASS |
| 10 | 562 | 69.2 | 103.1 | 154.8 | 2083.6 | 2159.3 | 0.0 | PASS |
| 25 | 572 | 69.3 | 272.8 | 401.1 | 2326.1 | 2484.0 | 0.0 | PASS |
