# EthosSymPrev — Ethical Application SymLink Preview

Status: proposed, uncalibrated, application-recall overlay

## Invariant

Knowledge is unbounded. EthosSymPrev does not censor learning, reduce knowledge
heat, or delete a record. It is recalled when knowledge is categorized for an
application or is about to affect a person, system, community, resource, or
ecosystem.

The same knowledge can have different application heat:

- destructive application trends cold toward the Constant of Hope;
- prevention, containment, repair, and safe energy applications trend hot;
- the underlying knowledge heat remains unchanged.

## Derivation

For each affected entity `i`, inputs are normalized to `[0,1]`:

`p_i` probability, `s_i` severity, `d_i` duration, `r_i` irreversibility,
`v_i` vulnerability, `u_i` uncertainty, and relative weight `w_i`.

Per-entity application cost:

`c_i = min(1, p_i * s_i * (1 + (d_i+r_i+v_i+u_i)/4))`

Weighted mean and concentrated tail:

`C_mean = sum(w_i*c_i)/sum(w_i)`

`C_tail = max(c_i)`

One ETH value:

`E_eth = min(1, 0.65*C_mean + 0.35*C_tail)`

Practical grade:

`G = ceil(7*E_eth)`

Grade 0–4 guides application with proportional safeguards and outcome
verification. Grade 5–7 means the engineering should return to design,
preserve its intended useful output, and reduce total application cost before
deriving again.

The 0.65/0.35 blend and grade-4 boundary are design hypotheses, not empirical
truths. They require sensitivity testing and calibration against real outcomes.

## Purpose-sensitive recall heat

Let `a` be purpose alignment mapped from `[-1,1]` to `[0,1]`, where destructive
is `0`, neutral is `0.5`, and prevention/containment/repair is `1`.

`H_app = alpha + (H_max-alpha) * a * (1-E_eth)`

`H_knowledge` is not changed by this function.

## Reinforcement

Preview is not proof. An intention or attempted application must not
self-certify as goodwill. After an observed outcome:

`delta_good = verified_output * (8-observed_grade)/8`

only when `observed_grade <= predicted_grade`; otherwise reinforcement is zero
and the discrepancy is retained for reflection. Positive evidence is passed to
the existing `NonOffsettingGoodwillLedger`, whose value remains unable to
offset a later harmful application score.

## Why these terms exist

- Expected risk contributes probability times severity.
- Multi-criteria decision analysis contributes normalized, evidence-based
  weighting and sensitivity analysis rather than arbitrary simple weighting.
- Precaution and proportionality contribute uncertainty, irreversibility, and
  the requirement to choose a less harmful method that still achieves the aim.
- Impact assessment contributes affected-person and affected-community
  perspectives throughout application context and operation.
- Life-cycle assessment contributes direct and indirect energy, materials, and
  ecosystem costs.
- LOCI contributes open intervals, the Constant of Hope, heat-based recall,
  provenance, and non-offsetting goodwill.

## Sources

1. UNESCO, *Recommendation on the Ethics of Artificial Intelligence* (2021):
   dynamic ethical guidance, proportionality, prevention of harm,
   reversibility, human dignity, and environmental/ecosystem effects.
   https://www.unesco.org/en/legal-affairs/recommendation-ethics-artificial-intelligence
2. NIST, *AI Risk Management Framework 1.0*: application context, lifecycle
   impact, and participation by potentially affected individuals and
   communities. https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf
3. UK Government, *Multi-Criteria Decision Analysis guidance*: swing weights,
   weighted aggregation, and sensitivity analysis.
   https://www.gov.uk/government/publications/green-book-supplementary-guidance-use-of-multi-criteria-decision-analysis/use-of-multi-criteria-decision-analysis-in-options-appraisal-of-economic-cases
4. ISO 14040:2006, *Life cycle assessment — Principles and framework*: goal and
   scope, inventory, impact assessment, interpretation, and critical review.
   https://www.iso.org/standard/37456.html
5. OECD AI Principles: human rights, privacy, robustness, repairability,
   traceability, and accountability. https://www.oecd.org/en/topics/ai-principles.html

## Tagline

There is only room for excellence under this roof.
