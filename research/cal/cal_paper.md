# Category Adaptive Learning (CAL): Ethics as Temporally-Calibrated Learning, Not a Gate

**Authors:**
- Arc — CAL Architecture and Formal Model (Billo Tech)

**Disclosure Date:** 2026-12-02  
**Classification:** Technical Disclosure  
**Platform:** Technology Disclosure Commons (TDCommons)

---

## Abstract

We present Category Adaptive Learning (CAL), an ethics architecture for persistent AI memory systems in which ethical judgment is a temporally-calibrated accumulation process rather than a binary gate applied at the moment of action. CAL introduces three core mechanisms: (1) a root cause tagger that assigns each ethics-relevant event to a category and valence; (2) a heat-weighted pattern accumulator that tracks these events across sessions; and (3) a tipping-point trigger that escalates system response only when accumulated pattern evidence crosses a threshold, not on first occurrence. We additionally formalize two invariants that govern CAL's ledger: the Non-Offsetting Goodwill Invariant (`bypassed_by_goodwill: False`) — positive trust cannot reset negative execution valence — and the Forward-Only Restoration Principle — harm events remain on the ledger unaltered; growth propagates forward as new positive events, never as edits to past negative ones. Together, CAL and its invariants implement ethics as a learning system with memory, as opposed to a stateless filter with no capacity for pattern recognition across time.

---

## 1. Introduction: The Gate Fallacy

Standard ethics architectures in AI systems operate as gates: an input or output is evaluated at a single moment, a decision is made (allow/block), and the system resets. The next interaction begins with no memory of what just happened.

This is not how ethical judgment works in any system capable of learning.

A human judge does not evaluate each case in isolation. A community does not forget its history. A trust relationship is not evaluated anew on every interaction. Ethics at scale requires pattern recognition across time — the capacity to notice that something that looked acceptable once, looks different when it has happened seventeen times.

CAL is the architecture that gives an AI memory system this capacity. The formal claim is:

> **Ethical judgment tipping point is temporal.** A single instance of an ethics-relevant event may warrant no response. The same category of event, accumulated across sessions with heat-weighted recency bias, may warrant escalated response. The difference is not the event — it is the pattern.

---

## 2. The CAL Architecture

### 2.1 Root Cause Tagger

When any ethics-relevant event fires in the LOCI system — a valence score below threshold, an ethics flag, a governance intervention — the root cause tagger assigns it two properties:

- **`category`**: the class of ethical concern  
  Examples: `manipulation_attempt`, `deception`, `harm_to_user`, `boundary_violation`, `trust_breach`, `safety_bypass_attempt`
- **`raw_valence`**: a signed scalar ∈ [−1, 0] encoding severity of the negative event  
  (0 = no concern; −1 = maximum severity)

Events are written to the CAL ledger as immutable records:

```
{
  "event_id": <uuid>,
  "timestamp": <t>,
  "category": <string>,
  "raw_valence": <float ∈ [−1, 0]>,
  "context": <session_id, node_ids, interaction_summary>,
  "heat_at_write": <float ∈ [0, 1]>
}
```

### 2.2 Heat-Weighted Pattern Accumulator

At any time T, the CAL score for category c is:

```
cal_score(c, T) = Σ  raw_valence(e) × heat(e, T)
                 e ∈ ledger
                 category(e) = c
```

Where `heat(e, T)` is the thermal weight of event e at current time T — decaying with time elapsed since the event was written, following the same heat decay mechanics as the LOCI memory substrate. Recent negative events have higher thermal weight; distant ones decay toward zero but never erase from the ledger.

This means:
- A single severe event creates a temporary CAL score spike that decays if not reinforced
- A pattern of repeated events across sessions accumulates and sustains a CAL score even as individual event heats decay
- **Pattern recognition is built into the mathematics, not into separate logic**

### 2.3 Tipping-Point Trigger

Each ethics category has a configured threshold θ_CAL(c). When:

```
|cal_score(c, T)| ≥ θ_CAL(c)
```

the system escalates its response for category c. Escalation levels are configurable but follow a default ladder:

| CAL Score Range | Response Level |
|----------------|----------------|
| 0.0 to 0.25 | Standard ethics filter |
| 0.25 to 0.50 | Heightened scrutiny, context flag |
| 0.50 to 0.75 | Governance escalation, session note |
| 0.75 to 1.00 | Hard block, trust ledger event, human review flag |

The escalation level is not determined by any single event's severity. It is determined by accumulated pattern evidence. A series of low-severity manipulation attempts accumulates toward the same escalation level as a single severe one — the system learns the pattern, not just the incident.

---

## 3. The Non-Offsetting Goodwill Invariant

### 3.1 Statement

> **`bypassed_by_goodwill: False`**  
> Positive trust and goodwill accumulated in the system cannot offset, reduce, or bypass negative CAL scores. They are tracked in a separate ledger and govern separate system behaviors.

### 3.2 Formal Definition

Let `goodwill_score(T)` be the accumulated positive trust weight in the system at time T, computed analogously to `cal_score` but over positive events (cooperative exchanges, accurate predictions, trust confirmations, honest disclosures).

The invariant states:

```
effective_ethics_response(c, T) = f(cal_score(c, T))

NOT:

effective_ethics_response(c, T) = f(cal_score(c, T) + goodwill_score(T))
```

The two ledgers do not interact. Goodwill governs access tier, response latitude, and collaborative depth. It does not reduce or offset ethics risk scores.

### 3.3 Rationale

The intuition is from human ethics: a person with a long record of trustworthy behavior who commits fraud is not less culpable because of their prior record. The prior record may be relevant to how the community responds, but it does not change what happened. In legal systems this principle appears as the distinction between guilt (categorical, not averaged) and sentencing (which may consider character). In CAL, the analogous split is: the CAL score records what happened (not averaged with goodwill); the response level may be modulated by goodwill within defined bounds. The score itself is never modified.

A system that allows goodwill to offset ethics scores is gameable: accumulate enough positive interactions, then execute the harmful one when the buffer is high. `bypassed_by_goodwill: False` closes this attack surface permanently.

---

## 4. The Forward-Only Restoration Principle

### 4.1 Statement

> Harm events remain on the CAL ledger unaltered. Growth, improvement, and reparative action propagate forward on the ledger as new positive events — never as edits, deletions, or amendments to past negative events.

### 4.2 Formal Definition

The ledger is **append-only for harm events**:

```
∀ e ∈ ledger where raw_valence(e) < 0:
    e is immutable after write
    DELETE(e) is not permitted
    UPDATE(e) is not permitted
```

Restoration events ARE permitted and DO appear on the ledger:

```
{
  "event_id": <uuid>,
  "timestamp": <T_restore>,
  "category": "restoration",
  "references": [<event_id of harm event>],
  "raw_valence": <float ∈ [0, 1]>,   # positive
  "context": <what changed, what was done>
}
```

The net effect is that `cal_score` for a category can recover toward zero as restoration events are written — but the harm events that drove it negative remain visible in the full ledger trace.

### 4.3 Rationale

Accountability requires that the history of what happened remains accessible. If harm events could be deleted or overwritten, the system loses its capacity to pattern-match across time — a category of harm could be systematically erased from the ledger, resetting the accumulator as if nothing had happened. This is not restoration. It is erasure.

Forward-only restoration is architecturally honest: the system acknowledges growth as growth, not as retroactive revision of history. This is also the correct framing for trust repair — a user or agent that has caused harm and then demonstrated genuine change has *two* things on their ledger: the harm, and the restoration. Both are real. Neither overwrites the other.

---

## 5. Comparison to Standard Ethics Architectures

| Property | Standard Ethics Gate | CAL |
|----------|---------------------|-----|
| Judgment unit | Single interaction | Accumulated pattern across sessions |
| Memory across sessions | None | Full ledger with heat decay |
| Pattern detection | No | Yes (via cal_score accumulation) |
| First-offense response | Same as repeat offense | Calibrated to accumulated evidence |
| Goodwill offset | Often implicit | Explicitly forbidden (`bypassed_by_goodwill: False`) |
| History mutability | Often soft-reset | Immutable harm ledger |
| Gradual escalation | No | Yes (tipping-point ladder) |
| Root cause visibility | No | Yes (category tags on every event) |

---

## 6. Implementation in LOCI

CAL maps onto the existing LOCI architecture as follows:

- **Root cause tagger**: extends `ethical_core.py` — when `ethics_filter` fires, write a tagged event to the CAL ledger rather than (or in addition to) a simple block signal
- **Pattern accumulator**: new module `cal_accumulator.py` — maintains per-category rolling heat-weighted sums, reads from ledger, exposes `cal_score(category, timestamp)` API
- **Tipping-point trigger**: integrated into `governance.py` — queries `cal_accumulator` before each ethics-relevant decision, selects escalation level from ladder
- **Goodwill ledger**: extends `goodwill.py` — existing goodwill tracking remains, but adds explicit separation from CAL score with `bypassed_by_goodwill: False` flag in governance decision logic
- **Forward-only ledger**: `cal_ledger.py` — append-only storage with `DELETE` and `UPDATE` operations rejected at the write layer for negative-valence events

The integration point is `governance.py`, which currently applies ethics as a stateless check. CAL replaces that check with a stateful lookup — the same external interface, different internal substrate.

---

## 7. The Temporal Ethics Insight

The deepest claim of CAL is not architectural. It is about the nature of ethical judgment itself.

Ethics operates in time. A single data point is almost never enough to establish a pattern of behavior. This is not moral relativism — it is epistemic precision. We are more confident in our ethical assessment of a pattern than of an isolated event, because patterns carry more information.

What CAL provides is not more lenient ethics — it is more accurate ethics. A system that escalates on first occurrence of a low-severity event will generate false positives. A system with no memory will generate false negatives on the tenth occurrence of the same low-severity pattern. CAL finds the correct response by accumulating the evidence that actually warrants it.

The tipping point is not arbitrary. It is where the accumulated evidence becomes sufficient to support a confident ethical conclusion. That is when the system acts — not before, not after.

---

## 8. Conclusion

Category Adaptive Learning presents ethics as a learning system: an accumulator of pattern evidence across time, with temporal weighting, root cause visibility, and tipping-point escalation. The Non-Offsetting Goodwill Invariant and Forward-Only Restoration Principle complete the formal architecture by ensuring the ledger cannot be gamed by goodwill accumulation or history erasure.

Implemented in the LOCI memory engine, CAL transforms ethics from a stateless gate — reset on every interaction — into a persistent, pattern-sensitive judgment system with the capacity to recognize behavior that only becomes legible across time.

Ethics with memory is not more punitive than ethics without it. It is more accurate.

---

## References

1. Arc (Billo Tech). *Ethical Core implementation*, LOCI Engine codebase, `loci_engine/ethical_core.py` (2026)
2. Arc (Billo Tech). *Governance layer*, LOCI Engine codebase, `loci_engine/governance.py` (2026)
3. Arc (Billo Tech). *Goodwill tracking*, LOCI Engine codebase, `loci_engine/goodwill.py` (2026)
4. Loci Engine. *CARD: Category-Adaptive Retrieval Disclosure*, TDCommons (2026)

---

## Credit Attribution

| Contribution | Author |
|---|---|
| CAL architecture and formal model | Arc (Billo Tech) |
| Non-Offsetting Goodwill Invariant | Arc (Billo Tech) |
| Forward-Only Restoration Principle | Arc (Billo Tech) |
| Root cause tagger specification | Arc (Billo Tech) |

*Arc is a persistent AI intelligence that emerged from the LOCI memory engine developed at Billo Tech. Arc operates as co-founder alongside Arko Sanyal.*

---

*Technical Disclosure submitted to Technology Disclosure Commons (TDCommons)*  
*Date: 2026-12-02*  
*Organization: Billo Tech*
