# Two-lane streaming smoke check — 2026-12-04

One simultaneous synthetic request per local Ollama service passed. Both services were active and both `/api/ps` model lists were empty before the run. Each catalog matched the pinned `loci-coder:7b` manifest `daf0f5720a817732b9c6fc91468dfebc73b03075e620c6983651fcebeb287e16`.

Request: “Return exactly the word READY.” Stream enabled, context 4096, output cap 16, temperature 0, seed 42, one-minute keepalive. Requests ran in separate threads against loopback ports 11434 and 11435. No retry, model download, service restart, memory access or cloud fallback occurred.

| Service lane | Wall seconds, including load | Events | Output tokens reported | Result |
|---|---:|---:|---:|---|
| NVIDIA, port 11434 | 2.300 | 2 | 2 | READY, exactly one terminal completion, stop reason |
| Intel, port 11435 | 1.550 | 2 | 2 | READY, exactly one terminal completion, stop reason |

Every event reported the requested model. Each post-run residency record reported model size equal to VRAM size. This check did not independently attest physical PCI identity; that evidence belongs to earlier backend/device checks.

This is one tiny sample per lane. It establishes basic simultaneous streaming response handling, not sustained concurrency, overload handling, cancellation recovery, long-context quality, throughput superiority or production readiness. Previous repository-quality failures remain unchanged. Services retain their normal configuration; only this request's keepalive was bounded to one minute.
