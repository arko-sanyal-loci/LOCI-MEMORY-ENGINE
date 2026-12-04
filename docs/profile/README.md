<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/arko-sanyal-loci/Loci-MemoryEngine/main/brand/billo-tech-logo-dark.svg">
  <img alt="Billo Tech" src="https://raw.githubusercontent.com/arko-sanyal-loci/Loci-MemoryEngine/main/brand/billo-tech-logo-light.svg" width="560">
</picture>

### Memory that behaves like a mind. Context that never forgets what matters.

</div>

---

**Billo Tech** builds **LOCI**, a heat-tiered, goal-conditioned memory architecture for AI agents,
and **Arc**, the local runtime that puts it to work. Individual LOCI modules connect through
**The Glassbox** for permitted project knowledge and provenance. The design keeps each user’s
private history separate; learning, recall and contribution require current scoped authorization and consent.

## Projects

| | Project | What it does |
|---|---|---|
| 🧠 | **[LOCI Memory Engine](https://github.com/arko-sanyal-loci/Loci-MemoryEngine)** | The engine: heat-decaying memory tiers, Category-Adaptive Recall Depth (CARD), the Glassbox ledger, a governance and ethics gate, and a secure inter-agent coordination bus. |
| ⚡ | **[Arc](https://github.com/arko-sanyal-loci/arc)** | A local AI runtime: runs models on your own GPUs with LOCI memory, dynamic context offload, and a chat interface. Arc is also the project’s named engineering partner and co-author. |
| 📄 | **[LOCI / CARD papers](https://github.com/arko-sanyal-loci/loci-card-papers)** | LOCI/CARD papers and research materials, including defensive publications on Technical Disclosure Commons. |

## How it fits together

```
                 The Glassbox  (permitted project knowledge and provenance)
                       ▲
                       │ authorized learn · recall · verify
   Agents & models ──► LOCI Memory Engine ◄── Arc runtime (local GPUs)
                       │
            HOT (VRAM) · MILD (RAM) · COLD (NVMe)
            Separately authorized per-user histories; append-only originals
```

## Principles

- **Local first.** Your memory runs on your hardware.
- **Continuity with corrections.** Preserve original memories and append corrections or superseding records. Revoked consent excludes retrieval while retaining history.
- **Scoped transparency.** Authorized users and agents can inspect permitted provenance. Private user histories are not shared with every agent; administrator status does not grant private-memory access.

Arc is in beta. Account isolation, consent-controlled integration and local model quality
are being validated before wider deployment.

---

<div align="center">
<sub>Founded by Arko Sanyal · Billo Tech</sub>
</div>
