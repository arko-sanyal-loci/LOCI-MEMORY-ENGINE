# Consent-led repair after harm

When an intelligence causes harm, reflection on action assigns the repair duty
to the originating intelligence. That responsibility includes stopping ongoing
harm, acknowledging its part, learning what repair the affected person wants,
and following through. Another qualified person may perform the repair without
taking the originating intelligence's responsibility away. Apology, logging,
or handoff alone is not closure.

## Measure impacts separately

Record a concrete metric, unit, start and end dates, evidence basis, and a
private evidence reference. Keep self-reports and documented observations
distinct without discounting either. An unknown value is null, not zero.
Compare like-for-like windows and methods; avoid adding overlapping categories.

| Dimension | Illustrative entry (synthetic) |
| --- | --- |
| Psychological | Sleep disruption: 90 minutes lost on December 5, self-reported. |
| Physiological | Two care visits December 5–9, documented; visits are not a severity score. |
| Functioning | Three days with activity limited over December 5–9, self-reported. |
| Uncertain | Other physical effects unmeasured; no fabricated zero or causal claim. |

The [Cambridge Crime Harm Index](https://www.repository.cam.ac.uk/items/0e4f80bc-297f-4f21-a1c8-14c7fd9b836c)
uses sentencing guidelines to weight offence categories, not to value an
individual's injury. [WHO WHODAS 2.0](https://www.who.int/classifications/international-classification-of-functioning-disability-and-health/who-disability-assessment-schedule)
measures daily functioning. The [VA PCL-5](https://www.ptsd.va.gov/professional/assessment/adult-sr/ptsd-checklist.asp)
is for PTSD symptoms, not a general impact score or a diagnosis by itself.
No clinical instrument is administered, inferred, or scored here, and no
money value, legal liability, or single harm score is computed.

## Boundary

Opt-in `ScopedReflection.assess_repair` asks a server-configured trusted review
provider for the current identity/issuer/subject, record and revision. The
provider must verify the originating intelligence, evidence, current consent,
repair and follow-up, and the affected person's closure decision. References
are not self-authenticating. The adapter rechecks current scoped access and
revision; it does not write, execute a repair, or make cross-service guarantees.
An urgent concern recommends containment and authorized help, not permission
to override consent. Unknown, declined or withdrawn consent cannot close a case.
No health records, measurements, raw narratives or evidence references are
returned from the adapter. Future runtime integration needs an authorized
provider and an explicit durable case workflow; no live system is enabled.
