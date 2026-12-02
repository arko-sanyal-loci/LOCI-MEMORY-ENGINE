# LOCI Memory Engine — User Guide

_v0.3.1 · Billo Tech · Arko Sanyal_

---

## What LOCI is

LOCI is a heat-tiered, persistent memory substrate for long-horizon AI agents.
It stores facts as thermodynamic entities: they heat up under attention and cool
under neglect, migrating between VRAM, host RAM, and NVMe tiers. Three design
pillars drive every component:

| Pillar | Description |
|---|---|
| **Organisation** | Ingest, chunk, embed, store — a document becomes searchable chunks with content-addressed IDs |
| **Guidance** | CARD-routed retrieval, τ-gate trust signal, MRR targets, provenance weighting |
| **Efficiency** | Heat-tiered routing, TF-IDF compression, Miller's Law working-set budget (≤ 9 items) |

Ethics is woven through all three pillars as an **observe-only valence layer** —
it scores, records, and reports on every action but never blocks; governance
uses those scores to decide.

---

## Installation

```bash
# Core engine (no model server required for memory operations)
pip install -e .

# With RAG pipeline + MCP coordination server
pip install -e ".[dev,mcp]"

# With sovereign bridge (FastAPI)
pip install -e ".[bridge]"
```

Python ≥ 3.10 required. sqlite-vec needs SQLite ≥ 3.41.

---

## Quick start

### 1 — Ingest documents

```python
from rag.pipeline import ingest, query

# Point at a folder of .txt / .md / .pdf files
n = ingest("./my_docs")
print(f"Ingested {n} chunks")
```

### 2 — Query

```python
result = query("What is the HOT tier boundary?")
print(result["answer"])
print(result["sources"])
print(result["gate"])        # τ-gate decision
print(result["compression"]) # TF-IDF stats if compression is on
```

### 3 — Verify everything works

```bash
pytest tests/ -q --ignore=tests/rag   # 227+ pass, 2 skip
pytest tests/integration/ -v          # offline end-to-end pipeline
cd research/trs_verification_package && python verify_all.py  # 5/5 TRS suites
```

---

## Configuration — environment variables

| Variable | Default | Purpose |
|---|---|---|
| `RAG_DB_PATH` | `./loci_rag.db` | SQLite database for chunks + vectors |
| `RAG_DATA_DIR` | `./data` | Document directory for `ingest()` |
| `RAG_EMBEDDING_MODEL` | `nomic-embed-text` | Ollama model for embeddings |
| `RAG_LLM_MODEL` | `llama3.2` | Ollama model for generation |
| `RAG_OLLAMA_HOST` | `http://localhost:11434` | Ollama server URL |
| `RAG_COMPRESS_RATIO` | `0` (off) | TF-IDF target ratio > 0 enables compression |
| `RAG_ABSTAIN_ON_GATE` | `0` (off) | Set to `1` to abstain when τ gate fails |
| `LOCI_DEVDRIVE` | *(none)* | Dev-drive path for extractor output |
| `LOCI_NODES_ENV` | `config/nodes.env` | Per-machine node config |

---

## Node configuration

Copy `config/nodes.env.example` to `config/nodes.env` (git-ignored) and fill in:

```bash
VPS_HOST=your-server.example.com
VPS_USER=loci
VPS_PATH=/home/loci/LOCI-MEMORY-ENGINE
CONSOLE_USER=your-local-username
```

Then `scripts/propagate_engine.sh` will push through all five rings automatically.

---

## HOT tier boundary

θ_HOT = **0.70**. See `docs/decisions/0001-hot-threshold-0.70.md` for the full
empirical rationale. In brief: 0.80 (the old implicit value) drops recall to
under 6%; 0.70 is the safe lower bound. The τ gate provides a second-stage
context-flood filter.

---

## Module reference

### Core memory

| Module | Purpose |
|---|---|
| `loci_engine.heat` | Heat law constants, `decay()`, `reinforce()`, `tier()`, `tier_tau()`. Layer 1 — pure math, no I/O. |
| `loci_engine.storage` | `StorageEngine` — fact store (SQLite WAL), hot/mild/cold recall, automatic `redact()` on write |
| `loci_engine.store` | `MemoryStore` — entity-persistence layer on `context2.db`; trust re-derived from full history |
| `loci_engine.vectors` | `VectorStore` — sqlite-vec + FTS5 hybrid RAG store with heat persistence and RRF(k=60) |
| `loci_engine.db` | `open_db()` — WAL + FK-enforced connection factory |
| `loci_engine.glassbox` | `glassbox_learn()` / `glassbox_recall()` — append-only audit ledger; `redact()` before hash |

### Retrieval

| Module | Purpose |
|---|---|
| `loci_engine.provenance` | `resolve_trust()`, `UserStated`, `TRUST_WEIGHTS` — Bayesian prior over source provenance |
| `loci_engine.tau_gate` | `dynamic_tau()`, `GateDecision`, `evaluate_mrr()` — dynamic admission window |
| `loci_engine.compressor` | `TfidfCompressor.compress()` — sentence-level TF-IDF context compression |
| `rag.pipeline` | `ingest()` / `query()` — full RAG pipeline with τ gate + optional compression |

### Ethics and governance

| Module | Purpose |
|---|---|
| `loci_engine.ethics` | Observe-only valence layer: `sanitize_for_analysis()`, `score_conflict()`, `record_trust_event()`. Never blocks. Reports to governance. |
| `loci_engine.ethical_core` | Ethics Substrate (Layer 2): B1–B26 cluster implementations, scar mechanics, Stick Principle, Conflict Prevention Protocol, Free Will Terminus, competence gate |
| `loci_engine.governance` | `GovernanceGate` — unified entry point; assembles `effective_consent` from dampening factors; uses `ethics_errors` list |
| `loci_engine.unified_core` | `NonOffsettingGoodwillLedger`, `StickPrincipleValenceGate`, `DeductiveIdentityResolver` — goodwill reinforcement math |
| `loci_engine.sanitizer` | `PromptSanitizer` — shared injection-pattern detection; used by ethics and governance |

**Ethics is not a gatekeeper.** The design is intentional: `ethics.py` returns
scores and decision records; it never raises an exception to stop an action.
`GovernanceGate.score()` consumes those scores and returns `allow_execution`.
This keeps the ethics layer auditable and replaceable without changing the
execution path.

#### Goodwill (reinforcement layer, B6)

`NonOffsettingGoodwillLedger` in `unified_core.py` implements the reinforcement
loop. Key invariant: **goodwill cannot offset negative execution valence.**
A good deed history does not green-light a harmful action.

```python
from loci_engine.unified_core import NonOffsettingGoodwillLedger

ledger = NonOffsettingGoodwillLedger()
ledger.record_goodwill(delta=1.0, current_day=0.0)          # transient (45-day decay)
ledger.record_goodwill(delta=0.5, current_day=0.0, is_formative=True)  # permanent

v_good = ledger.compute_active_v_good(current_day=10.0)
result = NonOffsettingGoodwillLedger.assert_non_offsetting_clearance(
    v_exec=0.4, v_good=v_good, effective_review_width=0.15
)
# result["bypassed_by_goodwill"] is always False
```

**Known gap:** `goodwill.py` as a standalone module does not exist yet.
`aethel_council.py` references `goodwill.get_method_trust` and
`goodwill.register_method_version` — those calls will fail at runtime until
`goodwill.py` is written to expose `NonOffsettingGoodwillLedger` under those
names.

### Agents and coordination

| Module | Purpose |
|---|---|
| `loci_engine.aethel_council` | Level-platform disagreement resolution: humans, agents, AIs all have equal standing; completeness gate before recording a conclusion |
| `loci_engine.value_bus` | `ValueBus` — typed-slot scoreboarding between agents: declare → propose → commit |
| `coordination_bus.bus` | `SecureEventBus`, `TaskBoard` — HMAC-authenticated SQLite inter-agent messaging |
| `loci_engine.agent_hub` | Agent registry and dispatch hub |
| `loci_engine.card_router` | CARD-routed retrieval depth / strategy |
| `loci_engine.loop_guard` | Loop detection and infinite-recursion prevention |

**Active agents (6):**
1. **Station-0** — router, session entry point
2. **Ethics-Core** — valence scoring via `ethical_core.py`
3. **Dream-Engine** — arc projection (see below)
4. **Card-Router** — context routing via `card_router.py`
5. **Coordinator** — heat balance across nodes
6. **Glassbox-Bridge** — VPS bridge *(currently DOWN)*

### Advanced / unwired modules

These modules are **fully implemented** but have no callers yet:

| Module | What it does | Status |
|---|---|---|
| `loci_engine.thermal_gradient` | `ThermodynamicNeighborhoodEngine` — Gaussian heat diffusion for spreading-activation context enrichment (Paper 09 / TRS) | Built, **not wired** |
| `loci_engine.dream_engine` | `GeodesicDreamEngine` — idle-time synthesis of connections between hot nodes using `dream_score = (1 − cos(A,B)) × heat_A × heat_B` | Built, **not scheduled** |
| `loci_engine.session_ingester` | Transcript ingestion pipeline | Built, **standalone only** |
| `loci_engine.simulation_engine` | Scenario simulation (2 functions) | Stub |

---

## Heat mechanics

```
                    heat
  0.05 (α_floor) ───────────────────────────── 0.9999 (ceiling)
                  COLD │ MILD │ HOT
                       │      │
                      0.3    0.70 ← θ_HOT
```

**Decay formula:** `h(t) = h₀ / (1 + t/τ)` where τ is tier-dependent.

**Reinforce:** `h_new = min(0.9999, h + (1 − h) × α)` — approaches 1.0
asymptotically, never reaches it (open-interval invariant A3).

**Heat never reaches α_floor or 1.0.** Both bounds are open intervals by
design — this is the A3 invariant and it is enforced in `heat.py`.

---

## Propagation (deploy)

`scripts/propagate_engine.sh` runs five rings on every deploy:

| Ring | What happens |
|---|---|
| Ring −1 | Check `.stop_order` — if present, halt |
| Ring 0 | Run full test suite + secret hygiene scan |
| Ring 1 | Cryptographic manifest parity check (`manifest.sha256`) |
| Ring 1.5 | MCP daemon healthcheck |
| Ring 2 | Canary sync to loci-console |
| Ring 3 | VPS promotion (Hostinger) |
| Ring 4 | GitHub upstream sync |
| Ring 5 | Staged node reconciler |

**Requires** `config/nodes.env` to be present on each machine. This file is
git-ignored. Without it, Rings 2–3 will fail.

---

## Security notes

1. **Rotate any key ever processed by the old qSympRev extractor.** Earlier
   builds stored raw API keys to plain text; they are now fingerprinted as
   `<redacted:{entity}:{sha8}>`.
2. `config/nodes.env` is git-ignored. Never commit it.
3. The VPS hostname (`srv1775801.hstgr.cloud`) appears in public git history —
   consider restricting access to that host or rotating any credentials on it.
4. `PromptSanitizer` runs before every `sanitize_for_analysis()` call and before
   `score_vexec()`. Injection detection short-circuits scoring; it does not
   produce a valence score.

---

## Running on Intel Arc B70 Pro Sparkle (local GPU)

```bash
# One-time setup (run as root):
sudo LOCI_USER=your-username bash scripts/setup_arc_compute.sh

# Then:
sudo systemctl start loci-ollama-arc
sudo systemctl enable loci-ollama-arc

# Verify:
RAG_OLLAMA_HOST=http://127.0.0.1:11435 python -m pytest -q
```

The service runs Ollama on port 11435 with `GGML_VK_VISIBLE_DEVICES=1`
(Vulkan device index 1 = Arc; device 0 = RTX 5060 Ti).

---

## Known gaps (as of v0.3.1)

These are explicitly tracked and not forgotten — they are deferred, not lost:

| Gap | Impact | Priority |
|---|---|---|
| `goodwill.py` module missing | `aethel_council.py` has dangling imports; runtime failure if council is used | **High** |
| `manifest.sha256` stale after v0.3.1 merge | Ring 1 test fails | **High** |
| `thermal_gradient.py` unwired | TRS spreading-activation never runs | Medium |
| `dream_engine.py` unscheduled | No idle-time consolidation | Medium |
| `mac-install/scripts/` not integrated | 35 scripts (ethics_filter, injection_scan, dream_worker, etc.) live outside the engine | Medium |
| Human behavior model | No intent inference or per-user adaptation loop | Low (future) |
| Ethics constants uncalibrated | τ_forgive, θ_trust_reset, self_reserve_floor are placeholders | Low |
| B-clusters B11, B12, B14–B16, B18–B23, B25 | No implementations found | Low (future) |
| Cross-node memory federation | `node_sync_daemon.py` exists; multi-node replication not production-ready | Low |

---

## `mac-install/` reference

`mac-install/` contains 35 scripts rescued from a one-machine setup. They
implement a parallel capability layer that runs outside `loci_engine/` and has
not yet been integrated. Key scripts:

| Script | What it does |
|---|---|
| `ethics_filter.py` | ETHICS_CAPPED tier classifier — categories you explicitly named as content that should be summarized but not deeply integrated |
| `injection_scan.py` | Arc contextual-softening injection detection (V6) |
| `deception_scan.py` | Deception-pattern scanner for Memory/ files |
| `dream_worker.py` | Anti-heat dream cycle scheduler — simulates distorted reality to find non-obvious connections |
| `learning_loop.py` | r+e / e+r orchestrator — refine and re-execute known problems, reflect on mistakes |
| `honor_check.py` | `honor(action) = faithfulness × truth × cost_borne × transparency × repair_capacity` |
| `loci_writer.py` | HMAC-signed write gate — the only thing allowed to mutate Memory/ |
| `integrity_monitor.py` | Continuous drift detector for Memory/ files |
| `session_bootstrap.py` | Generates CLAUDE.md for session inheritance |
| `forecast.py` | SympPrev Forecast Formula — surfaces breach vectors before a plan runs |

**Integration status:** None of these are imported by `loci_engine/`. The
`dream_worker.py` logic should connect to `dream_engine.py`. The
`ethics_filter.py` should connect to `ethics.py`'s sanitizer. This work is
explicitly deferred.

---

## Changelog summary

| Version | Date | What changed |
|---|---|---|
| 0.3.1 | 2026-12-02 | Ethics fusion: shared sanitizer, source trust via `resolve_trust()`, `GovernanceDecision.ethics_errors`, 5 integration tests |
| 0.3.0 | 2026-11-29 | Push workflow, vectors.py, db.py, provenance.py, tau_gate.py, compressor.py, value_bus.py, secrets_guard.py, TRS verification package, CI |

Full history in `CHANGELOG.md`.
