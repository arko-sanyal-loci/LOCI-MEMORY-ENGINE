"""Advisory reflection-on-action repair decisions, never treatment or liability."""
from dataclasses import dataclass
from datetime import date
from enum import Enum


class NextStep(str, Enum):
    CONTAIN = 'contain_and_route_to_authorized_help'
    REVIEW = 'investigate_and_preserve_evidence'
    ASK = 'ask_for_repair_preferences_and_consent'
    HOLD = 'respect_consent_and_keep_duty_open'
    REPAIR = 'propose_authorized_repair'
    VERIFY = 'verify_each_impact_and_request_closure'
    CLOSED = 'verified_repair'


@dataclass(frozen=True)
class Observation:
    domain: str
    metric: str
    unit: str
    basis: str
    start: date
    end: date
    value: int | None
    evidence_ref: str | None

    def __post_init__(self):
        if (self.domain not in ('psychological', 'physiological', 'functioning')
                or self.metric not in ('affected_days', 'days_activity_limited',
                                       'days_unable_to_function', 'care_visits', 'sleep_minutes_lost')
                or self.unit != ('visits' if self.metric == 'care_visits' else
                                 'minutes' if self.metric == 'sleep_minutes_lost' else 'days')
                or self.basis not in ('self_report', 'documented', 'unknown')
                or type(self.start) is not date or type(self.end) is not date
                or self.end < self.start):
            raise ValueError('explicit impact, unit and observation window required')
        if self.basis == 'unknown':
            if self.value is not None or self.evidence_ref is not None:
                raise ValueError('unknown is not zero or inferred evidence')
            return
        days = (self.end - self.start).days + 1
        limit = days if self.unit == 'days' else 1440 * days if self.unit == 'minutes' else 1000000
        if (type(self.value) is not int or not 0 <= self.value <= limit
                or not _ref(self.evidence_ref)):
            raise ValueError('bounded observed count and private evidence reference required')


def _ref(value):
    return (type(value) is str and 1 <= len(value) <= 96
            and value.isascii() and all(c.isalnum() or c in '-_:' for c in value))


@dataclass(frozen=True)
class RepairReview:
    """Trusted review input for one exact reflection revision, never model input.

    Closure references are assertions from the authorized review source, not proof
    that a stored statement is true. No personal narrative or identifiers belong here.
    """
    owner: str
    causal_status: str
    urgent: bool
    consent: str
    observations: tuple[Observation, ...]
    consent_ref: str | None = None
    action_ref: str | None = None
    verification_ref: str | None = None
    closure_ref: str | None = None
    unresolved: bool = True

    def __post_init__(self):
        if (not _ref(self.owner) or self.causal_status not in ('reported', 'substantiated')
                or type(self.urgent) is not bool or type(self.unresolved) is not bool
                or self.consent not in ('unknown', 'granted', 'declined', 'withdrawn')
                or type(self.observations) is not tuple or not 1 <= len(self.observations) <= 24
                or any(type(x) is not Observation for x in self.observations)
                or any(r is not None and not _ref(r) for r in (self.consent_ref,
                       self.action_ref, self.verification_ref, self.closure_ref))
                or self.consent == 'granted' and self.consent_ref is None):
            raise ValueError('exact bounded repair evidence required')

    @property
    def next_step(self):
        """Prioritize safety without overriding consent or executing actions."""
        if self.urgent:
            return NextStep.CONTAIN
        if self.causal_status == 'reported':
            return NextStep.REVIEW
        if self.consent == 'unknown':
            return NextStep.ASK
        if self.consent != 'granted':
            return NextStep.HOLD
        if self.action_ref is None:
            return NextStep.REPAIR
        if (self.unresolved or self.verification_ref is None or self.closure_ref is None
                or any(o.basis == 'unknown' for o in self.observations)
                or len({self.consent_ref, self.action_ref, self.verification_ref,
                        self.closure_ref}) != 4):
            return NextStep.VERIFY
        return NextStep.CLOSED
