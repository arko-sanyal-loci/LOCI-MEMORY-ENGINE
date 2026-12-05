"""Pinned offline display identity. No profile content is an authorization source."""
from dataclasses import dataclass
from hashlib import sha256
import json
import re


KEYS = frozenset({"canvas", "froge", "arc"})
FIELDS = frozenset({"key", "name", "role", "purpose", "voice", "stop_conditions"})
SHA = re.compile(r"[0-9a-f]{64}")
REPO = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")


@dataclass(frozen=True)
class OfflineModelProfile:
    key: str
    name: str
    role: str
    purpose: str
    voice: str
    stop_conditions: str

    def workspace_id(self, repo, model_sha256, *, lane=None):
        """Storage namespace selector only; still requires a real tenant grant."""
        if (not isinstance(repo, str) or not REPO.fullmatch(repo)
                or not isinstance(model_sha256, str) or not SHA.fullmatch(model_sha256)
                or (self.key == "froge" and lane not in ("small", "coder"))
                or (self.key != "froge" and lane is not None)):
            raise ValueError("exact project and model digest required")
        return "model-" + self.key + "-" + sha256(
            (repo + ":" + model_sha256 + ":" + (lane or "default")).encode()).hexdigest()[:40]


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate profile key")
        result[key] = value
    return result


def load_profiles(raw, expected_sha256):
    """Verify bytes against a host-pinned digest, not one provided by a model."""
    if (type(raw) is not bytes or not 0 < len(raw) <= 16384 or
            not isinstance(expected_sha256, str) or not SHA.fullmatch(expected_sha256)
            or sha256(raw).hexdigest() != expected_sha256):
        raise ValueError("offline profile pin mismatch")
    data = json.loads(raw, object_pairs_hook=_unique)
    if (type(data) is not dict or set(data) != {"schema", "profiles"}
            or data["schema"] != "billo-model-profiles-v1"
            or type(data["profiles"]) is not list or len(data["profiles"]) != len(KEYS)):
        raise ValueError("unsupported profile registry")
    result = {}
    for profile in data["profiles"]:
        if (type(profile) is not dict or set(profile) != FIELDS
                or any(type(v) is not str or not 0 < len(v.encode()) <= 1024
                       or not v.isprintable() for v in profile.values())
                or profile["key"] not in KEYS or profile["key"] in result):
            raise ValueError("invalid offline model profile")
        result[profile["key"]] = OfflineModelProfile(**profile)
    return result
