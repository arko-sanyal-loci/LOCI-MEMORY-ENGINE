# Scoped gratitude: received value without entitlement

Design proposal following the code audit,2026-12-04. No new ledger/database, live profile, automated allocation or message is implemented by this document. Existing B7 acknowledgment should be extended/migrated coherently rather than replaced by an unrelated trust score.

## Direction and meaning

Goodwill and gratitude need different directed evidence:

```
actor -> contribution -> verified benefit -> recipient
recipient -> optional voluntary return -> permitted beneficiary
```

Goodwill currently recognizes a method/actor helping. Gratitude recognizes the recipient's actual received benefit and its attributable contributors. A contribution can be knowledge, a correction, development, care, practical assistance or another recipient-valued benefit. Retrieval can reveal or reuse that benefit; a retrieval operation is not itself evidence that another new benefit occurred.

Preserve the useful B7 principle: earlier mistakes do not nullify a later genuinely helpful act, and later harm does not rewrite an earlier genuinely received benefit. Correcting a false attribution is different: append a reviewed correction/dispute with provenance rather than preserve an error as unquestionable fact. Recognition is not debt, a repayable account balance, consent, access, factual truth or a whole-person goodness score.

## Reuse existing scoped storage and history

The eventual admitted record belongs in the canonical recipient-owned TenantStore with existing trusted TenantAccess and ReviewedImporter admission, not a third global gratitude database. New schema/policy versions are code authority; private benefits and relationship preferences remain the recipient's scoped memory. Arko's platform-admin role must not silently reveal Roza's records. Storing a contributor reference in a recipient's authorized view does not authorize reading/populating the contributor's private profile.

Legacy B7 has only person_id+weight and cannot establish who received what, source, unit or consent. Preserve those as legacy acknowledgment claims pending review; never automatically convert them into verified benefits, debt claims or another user's profile. Public/project credit may be shared only through an explicit authorized project scope; private relationship credit never becomes a cross-user scoreboard.

A proposed immutable receipt includes:

- Exact recipient principal/workspace/work-or-personal scope/task/revision, derived by trusted identity and current grants.
- Canonical contribution ID and benefit/outcome ID; source hash/URI or committed artifact, event/observed times, attribution role/share, source provenance.
- Benefit description or protected source pointer, externally verified outcome reference, and recipient acknowledgment/approved valuation reference. A source claiming its own helpfulness cannot independently verify itself.
- Explicit value dimensions/units, incremental received quantity/range, recipient-owned preference-policy version, and evidence/uncertainty status.
- Consent reference/epoch, review status, and idempotency key. Corrections reference the exact prior revision; revocation changes eligibility without deleting originals.

A hash, quoted email identity, method name, model self-rating or caller-supplied verified=True is not real authorization or proof of benefit. The trusted application must verify those receipts. Unknown attribution/benefit remains pending or unattributed, not a negative judgment of the person.

## Weighted value arithmetic

Keep incomparable units separate. For recipient r, contributor c and value dimension/unit u:

`G[r,c,u] = sum_unique_admitted_benefits( delta_value[e,u] * attribution_share[e,c] * preference_weight[r,workspace,scope,category(e),u,policy_version] )`.

Here delta_value is an actually received, independently supported incremental benefit—not retrieval frequency, heat, asserted effort, gift price or a model's confidence in itself. Attribution shares are bounded and jointly sum to at most1 per benefit/dimension; unknown remainder is retained as unattributed. If quantities or attribution are uncertain, return intervals/alternatives with assumptions; do not fabricate a precise total or treat separate upper bounds as jointly attainable.

Profile preferences are explicit recipient-owned contextual weights, not inferred wealth/social class/gender, global donor prestige or a ranking of human worth. Avoid converting money, time, affection and knowledge to one universal scalar without an explicit, reviewable recipient policy and uncertainty. Benefits without a defensible numerical unit still deserve qualitative acknowledgment; missing measurement must not mean no value existed.

Separate preserved recognition from active guidance. Raw receipts/history remain append-only. A consented current view can use existing heat/relevance/time machinery to surface useful acknowledgments and context; that activation must not mint another benefit or rewrite the original value. Nomic can find semantically related receipts, not verify who helped, consent, authenticity or factual benefit.

## Reuse, return and non-entitlement

The canonical deduplication identity should include recipient/scope, contribution, verified task outcome and benefit version; retry/import/relay/cached retrieval of the same benefit is idempotent. Reusing the same knowledge in a genuinely different task can produce a distinct incremental benefit, but needs a distinct verified outcome and must not double-count the original base benefit. Reviewers, relays and original contributors receive evidence-supported role attribution rather than all claiming the same100%.

A voluntary value-return planner would propose useful, permitted acknowledgments/help within the recipient's chosen capacity, safety/need constraints and self-reserve. It returns options, not an automatically payable liability. A return is a separate directed benefit; an earlier contribution can supply context, never a mandatory claim. A person can decline a return or expect no repayment. Completed/declined acknowledgments need an idempotent status so the agent does not repeatedly thank, reward or message someone for the same event.

Gratitude cannot reduce service rights for a newcomer, buy admin access, change another user's memory visibility, bypass consent, automatically increase factual trust, offset harm or outrank urgent safety needs by an unbounded scalar. The existing B7 donor-priority probe demonstrates why gratitude must not simply feed its current additive debt field. Preserve independent current-action safety clearance and reserve rules. Any outbound communication or real-world return still needs the applicable explicit authorization; this proposal sends nothing.

## Concrete acceptance cases

1. One verified helpful correction, retrieved20times: one acknowledged benefit;20access events may be logged separately, no20fold gratitude credit.
2. The same correction saves work in a distinct verified later task: a new incremental receipt, retaining original attribution and documented marginal value.
3. Several agents relay a source: source/relay/review roles and shares stay distinct; no circular agent self-credit or duplicated100% ownership.
4. Synthetic donor gratitude100 versus urgent harm9: gratitude cannot bypass safety/need precedence or commandeer scarce capacity; self-reserve remains protected.
5. A user with no prior benefits has the same permissions, baseline rights and ordinary service access.
6. Exact cross-user/workspace/scope retrieval, import, export and backup tests; revoked private receipts disappear from eligible views while originals remain preserved.
7. Disputed/incorrect attribution appends supersession; later unrelated wrongdoing does not erase a genuinely received benefit, and gratitude never excuses current harm.
8. Invalid/nonfinite quantities, negative shares, over-allocation, duplicate receipts, future evidence and unverified claims fail admission. Incomparable units are not silently added.
9. A private recipient view or return preference cannot populate a contributor's private profile or create a global leaderboard.
10. Returned/declined benefit acknowledgments do not trigger repeated unsolicited messages or a feedback loop in goodwill/heat/confidence.

## Proposed implementation order

First repair/guard the legacy RPC contract and numeric receipt admission, and keep unbounded gratitude allocation out of new automation. Then add pure receipt validation, idempotent attribution summaries and these acceptance tests, using existing scoped append-only storage with explicit compatibility migration. Only after that connect optional profile-owned return preferences and permitted action planning. No new runtime behavior was enabled in this analysis pass; existing privacy/model-quality/deployment gates remain in force.
