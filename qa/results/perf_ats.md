# ATS scoring load test

Endpoint: `POST /api/v1/ats/analyze-candidate` - 12 s per level. SLO: p95 <= 500 ms, errors <= 1.0%.

| Concurrency | Requests | RPS | p50 ms | p95 ms | p99 ms | Max ms | Errors % | SLO |
|---|---|---|---|---|---|---|---|---|
| 1 | 1119 | 93.2 | 9.0 | 11.2 | 12.4 | 2029.1 | 0.0 | PASS |
| 5 | 1408 | 117.0 | 37.1 | 48.5 | 57.9 | 2082.1 | 0.0 | PASS |
| 10 | 1183 | 98.0 | 83.5 | 109.4 | 127.3 | 2137.1 | 0.0 | PASS |
| 25 | 1212 | 99.6 | 208.4 | 244.2 | 2210.6 | 2517.4 | 0.0 | PASS |
