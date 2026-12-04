# Goodwill, gratitude and received value — exact code audit

2026-12-04. Source base `8193a172c79cf0dfc4b66151f47741957e257404`; inspected goodwill/ethical/provenance/storage files are unchanged by the separate forecast work. Public code and synthetic probes only. No private profiles, messages, real memory, live allocation, service changes or inference were accessed by this reviewer.

## Main finding

**Gratitude is present, but received-value accounting is incomplete and unscoped.** B7 already records the principle that a genuine helpful act remains acknowledged regardless of earlier/later conduct. B6 goodwill instead tracks positive method outcomes. Neither currently provides a verified, recipient-scoped account of value received from named contributors with conservation, deduplication and provenance. Extend/reconcile those existing concepts rather than introduce another global live ledger.

## Existing APIs and direction

| Existing component | What the code actually records | Missing for requested received-value accounting |
|---|---|---|
| B6 `NonOffsettingGoodwillLedger` | In-memory transient events `(time,delta,weight,formative)` and an aggregate formative total. Positive increments map through tanh; transient decay45days. No beneficiary/source direction is represented. [unified_core.py:180–224](https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE/blob/8193a172c79cf0dfc4b66151f47741957e257404/loci_engine/unified_core.py) | No event/benefit ID, contributor, recipient, workspace/scope, task/revision, verification receipt, units, allocation share or consent reference. Formative totals lose event-level provenance and do not retain a per-event future-time filter. |
| `goodwill.py` public registry | Process-global dictionary keyed only by `method_id`; register versions, record helped outcome, root-cause/forward restoration, summarize method trust. Repeated registration preserves the same ledger. [goodwill.py:74–96,99–176,179–264](https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE/blob/8193a172c79cf0dfc4b66151f47741957e257404/loci_engine/goodwill.py) | A method's positive performance is not evidence that the agent received value from a particular person. No per-user partition or delivery/recipient acknowledgment. Restoration appends a positive event from caller-supplied narrative/category without verifying a new real benefit. |
| B7 `GratitudeDebt` | `person_id` identifies the person who helped; `intrinsic_weight` is returned unchanged. Genuine act is independent of the helper's prior/subsequent conduct and separated from character judgment. [ethical_core.py:633–662](https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE/blob/8193a172c79cf0dfc4b66151f47741957e257404/loci_engine/ethical_core.py) | Closest existing inbound concept, but no recipient, task, source event, verification, units, time, deduplication, scope or revocation. Constructor itself does not validate the supplied weight. “Debt” is not a safe synonym for automatic entitlement. |
| B7 self-allocation resolver | Ranks claims by unmet harm minus substitutability plus agency bonus plus unbounded nonnegative gratitude input, then allocates finite capacity while preserving a hard self-reserve. [ethical_core.py:665–785](https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE/blob/8193a172c79cf0dfc4b66151f47741957e257404/loci_engine/ethical_core.py) | No source/recipient/consent validation of gratitude claims; large gratitude can dominate urgent need. It is a resource-allocation heuristic, not a verification of value received or an authority grant. |
| B10 `ethics.get_method_trust` | Separate method-keyed signed trust events and decay in `EthicsGate._trust_ledger`, used by governance for dampening. [ethics.py:1882–1970](https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE/blob/8193a172c79cf0dfc4b66151f47741957e257404/loci_engine/ethics.py), [governance.py:102–137](https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE/blob/8193a172c79cf0dfc4b66151f47741957e257404/loci_engine/governance.py) | Despite similar naming, this is not the B6 positive registry. Do not create a third competing “trust” score or infer donor gratitude from method trust. Dampening does not establish actual user consent. |
| Legacy direct `record_goodwill` RPC | Calls `ledger.record_goodwill_action(action_id,actor,...)` on declared `NonOffsettingGoodwillLedger`. That class implements `record_goodwill`, not that method. [mcp_server.py:475,961–968](https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE/blob/8193a172c79cf0dfc4b66151f47741957e257404/loci_engine/mcp_server.py) | Static adapter contract mismatch; this is not a working received-value API. No MCP server was launched during this audit. |

No sanctions-manager class or scoped value-return ledger was found in the inspected engine files. This is a bounded code audit, not proof that no other repository contains such a proposal.

## Existing invariant worth preserving

`assert_non_offsetting_clearance` decides clearance from current execution valence/review band and returns `bypassed_by_goodwill=False` independently of goodwill. Gratitude must not pay off unsafe behavior, negate consent requirements, buy privileges, elevate a user's role, change factual correctness or erase harm history. This helper itself is not an authentication boundary.

B7's history-independent recognition is valuable: later harm does not falsify a genuinely received earlier benefit; earlier mistakes do not invalidate a genuinely helpful later act. That does not require retaining an erroneous attribution as true forever. Corrections/disputes should append provenance-linked supersession while preserving originals, and revoked private material must leave the authorized retrieval view without destructive rewriting.

## Synthetic diagnostics supplied by root

See [probes.json](probes.json). These are isolated code diagnostics, not observed exploitation or live allocations:

- The B7 constructor returns a negative weight(-1) unchanged. **The allocator separately rejects negative gratitude values**; this does not demonstrate bypassing its negative-value validation.
- With capacity1/reserve0.1, gratitude100/harm0/ask0.8 ranks ahead of urgent harm9/gratitude0/ask0.8. It receives0.8; urgent need receives≈0.1. Self-reserve remains intact. The issue is an unbounded gratitude preference, not a failed reserve invariant.
- Repeating the same unidentified positive goodwill call raises tanh-derived active value≈0.76159→0.96403. Without a receipt/benefit ID, the API cannot distinguish duplicate replay from genuinely new help; the second call is not independently proven fraudulent.
- The supplied ledger lacks `record_goodwill_action`, corroborating the RPC mismatch statically. No server behavior was exercised.

Additional source-level numerical gaps: B6 entry points do not comprehensively validate finite delta/day/weight or nonnegative weight. Do not reuse these as new verified-value admission without an explicit validation layer. This audit does not change those interfaces.

## Reusable provenance and identity primitives

- [ethical_core.py:203–231](https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE/blob/8193a172c79cf0dfc4b66151f47741957e257404/loci_engine/ethical_core.py) provides delimited source attribution hashing and a rule to credit only what evidence shows. A hash binds bytes, not truth, consent, authorship authentication or actual recipient benefit.
- [ethics.py:663–743](https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE/blob/8193a172c79cf0dfc4b66151f47741957e257404/loci_engine/ethics.py) provides a tamper-evident provenance log; its own docs say it is not access control. It has no tenant boundary by default.
- [provenance.py:1–59](https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE/blob/8193a172c79cf0dfc4b66151f47741957e257404/loci_engine/provenance.py) distinguishes live `UserStated` input from relayed/model-derived content. This is a convention-backed code boundary, not cryptographic proof; a quoted person's self-credit claim is not a verified receipt.
- [build_credit_ledger.py:1–21](https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE/blob/8193a172c79cf0dfc4b66151f47741957e257404/scripts/build_credit_ledger.py) reuses the provenance ledger and actual Git metadata. Repository authorship/role attribution should remain separate from evidence that someone delivered a benefit to a particular recipient.
- [tenant_storage.py:35–54,97](https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE/blob/8193a172c79cf0dfc4b66151f47741957e257404/loci_engine/tenant_storage.py), [tenant_access.py:60–113](https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE/blob/8193a172c79cf0dfc4b66151f47741957e257404/loci_engine/tenant_access.py) and [reviewed_import.py:78](https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE/blob/8193a172c79cf0dfc4b66151f47741957e257404/loci_engine/reviewed_import.py) offer exact principal/workspace/work-or-personal binding, immutable revisions, trusted current per-operation grants and reviewed import admission. These are the appropriate future storage/admission foundation, not an extra unscoped database. They still require actual live policy wiring.
- [store.py:119–196](https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE/blob/8193a172c79cf0dfc4b66151f47741957e257404/loci_engine/store.py) reinforces entity heat on touches. Retrieval frequency/staging heat is **not newly received value** and must not mint gratitude credit.

## Minimal opt-in model/API proposal — no implementation

Treat gratitude as **recipient-scoped acknowledgment of a verified received benefit**, not a donor's permanent goodness or debt owed by the recipient. Extend B7 with a pure receipt/summary view over admitted canonical append-only records. Keep legacy B6 behavior separate pending an explicit compatibility plan.

An admitted receipt minimally needs an exact recipient principal/workspace/scope/task/revision binding; canonical benefit/event ID; contributor and contribution-role references; observed/occurred time; provenance hash/reference; independently checked outcome and recipient acknowledgment references; explicit valuation units and policy revision; and attributed shares/weights with documented meaning. Pending/unknown attribution remains pending/unknown rather than becoming confident self-credit.

A pure `summarize_received_value(binding, receipts, as_of, valuation_policy)` can return per-benefit, per-contributor, unit-preserving weighted attribution plus source references and exclusions. It must not write profiles, grant consent, read another user's database, call the existing allocator or send a thank-you. If a voluntary return is represented, it is a separate directed benefit with its own evidence/recipient; a link to an earlier benefit is context, never an automatically payable liability. Do not sum money, time, affection and knowledge into one universal scalar without an explicit recipient-owned valuation model and uncertainty disclosure.

### Required invariants

1. **Direction and conservation:** source contributor→actual recipient benefit. Contributor shares per benefit must not exceed100%; a relay, retrieval, paraphrase or citation does not become the original author. Unknown share remains unattributed. Separate actual verified value from anticipated value.
2. **Deduplication:** canonical benefit/recipient/task identity survives retries/imports/relay copies. Retrieval/access counts never create new benefit events. A genuinely later marginal benefit needs a distinct verified outcome; no repeated credit for the same base benefit.
3. **No circular self-credit:** source claims cannot verify their own value; agent-generated acknowledgment cannot independently validate agent success. Self-evaluation and recipient acknowledgment are separate evidence roles.
4. **No entitlement or moral licensing:** no repayment obligation, access, privilege, consent relaxation, factual-trust increase, reserve-floor override or whole-person ranking from gratitude totals. Preserving a benefit does not excuse later harm; preserving harm does not erase a benefit.
5. **Scoped profiles:** each recipient's private relationship/task history remains in that recipient's authorized scope. It is not a shared scoreboard or permission to populate the contributor's private database. Administrator code authority does not imply private-memory read authority.
6. **Consent and provenance:** current policy must authorize admission, retrieval, export and any acknowledgment communication separately. Revocation hides affected private evidence from retrieval while originals remain preserved. A hash or self-reported email identity is not that consent.
7. **Numerical honesty:** finite nonnegative unit values and explicit bounded shares; deduplication; no future evidence; no arbitrary personal worth probability. Incomparable units stay separate. Missing verification is unknown, not a negative person judgment.
8. **No automatic allocation:** the existing unbounded B7 gratitude score should not silently become a mandatory resource claim. Any future allocation use needs explicit bounded policy and safety/need precedence, independently reviewed; no such behavior is implemented by this proposal.

## Outcome of this pass

The missing piece is not the word “gratitude”; it is a scoped, provenance-grounded received-benefit model and its safe relationship to existing B6/B7/B10 APIs. Root is preparing a separate weighted-receipt design. This audit proposes no new database, behavior change, messaging, profile population or automatic action, and does not treat the conceptual proposal as deployed capability.
