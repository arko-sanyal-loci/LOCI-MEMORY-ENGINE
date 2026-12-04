"""Pure local route planning. Profiles are attestations, not runtime GPU checks.

No I/O, retries, downloads or cloud fallback. Caller must dispatch with fresh
artifact/device checks and enforce the returned timeout and token limits.
"""
from dataclasses import dataclass
import re

TASKS = frozenset({'embedding', 'coding', 'reasoning', 'summary', 'classification'})
PRIVACY = frozenset({'personal', 'work', 'public'})


def integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{name} must be an integer in [{low}, {high}]')


@dataclass(frozen=True)
class Request:
    task: str
    complexity: int
    input_tokens: int  # actual tokenizer count, including template/system/tools
    output_tokens: int  # includes hidden thinking tokens where supported
    timeout_ms: int
    privacy: str
    thinking: bool = False

    def __post_init__(self):
        if self.task not in TASKS or self.privacy not in PRIVACY:
            raise ValueError('unsupported task or privacy')
        integer(self.complexity, 'complexity', 0, 3)
        integer(self.input_tokens, 'input_tokens', 1, 32768)
        integer(self.output_tokens, 'output_tokens', 0, 4096)
        integer(self.timeout_ms, 'timeout_ms', 100, 300000)
        if type(self.thinking) is not bool:
            raise ValueError('thinking must be bool')
        if self.task == 'embedding' and (self.output_tokens or self.thinking):
            raise ValueError('embedding has no generation budget or thinking')
        if self.task != 'embedding' and not self.output_tokens:
            raise ValueError('generation needs an output budget')


@dataclass(frozen=True)
class Profile:
    name: str
    model: str  # exact local tag; immutable digest checked again at dispatch
    digest: str  # complete artifact SHA256
    lane: str  # one physical GPU, never aggregated VRAM
    tasks: frozenset
    complexities: frozenset
    privacy: frozenset
    context_tokens: int
    output_tokens: int
    required_vram_mib: int  # measured peak incl KV/runtime at this context cap
    minimum_timeout_ms: int  # conservative observed admission floor, not SLA
    validated: bool
    thinking: bool = False
    priority: int = 0

    def __post_init__(self):
        if not re.fullmatch(r'[\w.-]+', self.name) or not re.fullmatch(r'[\w.-]+', self.lane):
            raise ValueError('invalid profile or lane identifier')
        if not re.fullmatch(r'[\w./-]+:[\w.-]+', self.model) or 'cloud' in self.model.lower():
            raise ValueError('explicit local model tag required')
        if not re.fullmatch(r'[0-9a-f]{64}', self.digest):
            raise ValueError('complete artifact digest required')
        for values, allowed in ((self.tasks, TASKS), (self.privacy, PRIVACY)):
            if type(values) is not frozenset or not values or not values <= allowed:
                raise ValueError('invalid capability set')
        if type(self.complexities) is not frozenset or not self.complexities:
            raise ValueError('complexities must be a nonempty frozenset')
        for value in self.complexities:
            integer(value, 'complexity', 0, 3)
        for name, low, high in (('context_tokens', 1, 32768), ('output_tokens', 0, 4096),
                                ('required_vram_mib', 1, 1048576), ('minimum_timeout_ms', 100, 300000),
                                ('priority', 0, 100)):
            integer(getattr(self, name), name, low, high)
        if type(self.validated) is not bool or type(self.thinking) is not bool:
            raise ValueError('validation and thinking must be bool')


@dataclass(frozen=True)
class Hardware:
    lane: str
    free_vram_mib: int
    available: bool = True
    busy: bool = False

    def __post_init__(self):
        integer(self.free_vram_mib, 'free_vram_mib', 0, 1048576)
        if type(self.available) is not bool or type(self.busy) is not bool:
            raise ValueError('hardware flags must be bool')


@dataclass(frozen=True)
class Plan:
    profile: str
    model: str
    digest: str
    lane: str
    context_tokens: int
    output_tokens: int
    timeout_ms: int
    thinking: bool
    privacy: str
    retries: int = 0


class RouteUnavailable(ValueError):
    pass


def plan(request, profiles, hardware):
    """Choose smallest admitted complexity profile; refuse when it is blocked.

    Preference is configured priority then stable name. Busy/missing preferred
    hardware does not silently escalate to another (possibly costly) profile.
    No default active catalog: deployer must supply locally validated evidence.
    """
    if not isinstance(request, Request):
        raise ValueError('Request required')
    profiles, hardware = tuple(profiles), tuple(hardware)
    if any(not isinstance(p, Profile) for p in profiles) or any(not isinstance(h, Hardware) for h in hardware):
        raise ValueError('typed profiles and hardware required')
    if len({p.name for p in profiles}) != len(profiles) or len({h.lane for h in hardware}) != len(hardware):
        raise ValueError('duplicate profile or hardware lane')
    candidates = [p for p in profiles if p.validated and request.task in p.tasks
                  and request.complexity in p.complexities and request.privacy in p.privacy
                  and (not request.thinking or p.thinking)]
    if not candidates:
        raise RouteUnavailable('no validated local profile for this request')
    chosen = min(candidates, key=lambda p: (p.priority, p.name))
    if request.input_tokens + request.output_tokens > chosen.context_tokens or request.output_tokens > chosen.output_tokens:
        raise RouteUnavailable('token budget exceeds validated profile; split task explicitly')
    if request.timeout_ms < chosen.minimum_timeout_ms:
        raise RouteUnavailable('deadline below validated admission floor')
    device = next((h for h in hardware if h.lane == chosen.lane), None)
    if not device or not device.available or device.busy:
        raise RouteUnavailable('preferred device unavailable; queue or replan explicitly')
    if device.free_vram_mib < chosen.required_vram_mib:
        raise RouteUnavailable('insufficient free VRAM on chosen physical device')
    return Plan(chosen.name, chosen.model, chosen.digest, chosen.lane,
                chosen.context_tokens, request.output_tokens, request.timeout_ms,
                request.thinking, request.privacy)
