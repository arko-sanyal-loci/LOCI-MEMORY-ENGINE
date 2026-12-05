"""Local coding retrieval and receipt-gated reflection; no model or network on import."""
from dataclasses import dataclass
import hashlib
import json
import re

from .offline_model_profiles import OfflineModelProfile


ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
SHA = re.compile(r"[0-9a-f]{64}")
REVISION = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
WORD = re.compile(r"[a-z0-9]+")
LANE = {"small": "intel", "coder": "nvidia"}
VERSION = "code-corpus-1"


@dataclass(frozen=True)
class Note:
    key: str
    specialty: str
    roles: tuple
    tags: str
    guidance: str
    source: str


CORPUS = (
    Note("sqlite-bind", "data", ("small", "coder"), "sqlite sql bind parameter placeholder query",
         "Bind data values with placeholders; do not assemble value literals from user strings.",
         "https://docs.python.org/3/library/sqlite3.html#how-to-use-placeholders-to-bind-values-in-sql-queries"),
    Note("sqlite-tx", "data", ("coder",), "sqlite commit rollback transaction write",
         "Make the transaction boundary explicit and test that errors do not leave partial writes.",
         "https://docs.python.org/3/library/sqlite3.html#transaction-control"),
    Note("git-diff-check", "review", ("small", "coder"), "git diff conflict marker whitespace patch",
         "Use git diff --check to flag introduced conflict markers and whitespace errors; run tests separately.",
         "https://git-scm.com/docs/git-diff#Documentation/git-diff.txt---check"),
    Note("python-tests", "testing", ("small", "coder"), "python unittest fixture test assertions cases",
         "Use explicit assertions for expected behavior. Cover a normal case and a failure case.",
         "https://docs.python.org/3/library/unittest.html"),
    Note("path-resolve", "filesystem", ("coder",), "path resolve symlink directory filesystem local root",
         "Resolve paths before ancestry checks; a string prefix comparison is not a containment check.",
         "https://docs.python.org/3/library/pathlib.html#pathlib.Path.resolve"),
    Note("python-cleanup", "testing", ("coder",), "unittest setup teardown cleanup resource fixture",
         "Register cleanup when acquiring a test resource so it is attempted even if setUp later fails.",
         "https://docs.python.org/3/library/unittest.html#unittest.TestCase.addCleanup"),
)


@dataclass(frozen=True)
class Scope:
    """Construct in the authenticated host, never from model-provided fields."""
    owner: str
    repo: str
    role: str
    model_sha256: str

    def __post_init__(self):
        if not (isinstance(self.owner, str) and ID.fullmatch(self.owner)
                and isinstance(self.repo, str) and ID.fullmatch(self.repo)
                and isinstance(self.role, str) and self.role in LANE
                and isinstance(self.model_sha256, str) and SHA.fullmatch(self.model_sha256)):
            raise ValueError("invalid coding scope")

    @property
    def key(self):
        return hashlib.sha256(json.dumps(
            (self.owner, self.repo, self.role, self.model_sha256, VERSION),
            separators=(",", ":")).encode()).hexdigest()


def _terms(value):
    return set(WORD.findall(value.lower()))


class LearningLane:
    """Local knowledge selection and a narrow adapter to existing ScopedReflection."""

    def __init__(self, scope, *, profile, authorize, approved_notes, reflection):
        if not isinstance(scope, Scope) or not callable(authorize) or not callable(approved_notes):
            raise ValueError("invalid host-owned coding scope")
        if not isinstance(profile, OfflineModelProfile) or profile.key != "froge":
            raise ValueError("Froge profile required for coding memory")
        self.scope = scope
        self._workspace = profile.workspace_id(scope.repo, scope.model_sha256, lane=scope.role)
        self._authorize = authorize
        self._approved_notes = approved_notes
        self._reflection = reflection
        self.require_current_scope()

    @property
    def workspace(self):
        return self._workspace

    def require_current_scope(self):
        """Recheck at prepare, dispatch and result release, never trust model text."""
        if self._authorize(self.scope) is not True:
            raise PermissionError("coding memory scope unavailable")

    def retrieve(self, question, *, specialty, limit=2, use_reflection=True):
        """Return attributed guidance, never raw previous prompts or outputs."""
        self.require_current_scope()
        if not (isinstance(question, str) and len(question.encode()) <= 4096
                and specialty in {"data", "review", "testing", "filesystem"}
                and type(limit) is int and 1 <= limit <= 3
                and type(use_reflection) is bool):
            raise ValueError("invalid bounded retrieval")
        approved = self._approved_notes(self.scope) if use_reflection else frozenset()
        allowed = {note.key for note in CORPUS if self.scope.role in note.roles}
        if (type(approved) is not frozenset or len(approved) > len(allowed)
                or not approved <= allowed):
            raise PermissionError("invalid reviewed-note set")
        query = _terms(question)
        matches = [(len(query & _terms(note.tags)), note)
                   for note in CORPUS if specialty == note.specialty and note.key in allowed]
        # Approved evidence only breaks relevance ties, never creates a match.
        ranked = sorted((entry for entry in matches if entry[0]),
                        key=lambda x: (-x[0], -(x[1].key in approved), x[1].key))
        self.require_current_scope()
        return tuple(entry[1] for entry in ranked[:limit])

    def record_candidate(self, credential, *, goal_id, task_id, attempt_id,
                         repo_revision, artifact_sha256, suite_sha256, note_id):
        """Write a fixed, source-linked hypothesis via the current LOCI store."""
        self.require_current_scope()
        note = next((n for n in CORPUS if n.key == note_id and self.scope.role in n.roles), None)
        if note is None or not isinstance(repo_revision, str) or not REVISION.fullmatch(repo_revision):
            raise ValueError("coding candidate needs an allowed note and exact repository revision")
        value = {
            "goal_id": goal_id, "task_id": task_id,
            "step_type": "coding-" + self.scope.role + ":" + self.scope.key,
            "attempt_id": attempt_id,
            "contract_sha256": hashlib.sha256(json.dumps(
                [VERSION, self.scope.key, repo_revision, note.key],
                separators=(",", ":")).encode()).hexdigest(),
            "artifact_sha256": artifact_sha256, "suite_sha256": suite_sha256,
            "what_did": "Ran a scoped coding attempt against " + repo_revision,
            "how_better": "Compare this note against a matched no-retrieval control.",
            "lesson": note.key + " | " + note.source,
        }
        self.require_current_scope()
        identity = self._reflection.access.authorized_identity(
            credential, self.workspace, "work", "reflect")
        if identity.principal != self.scope.owner:
            raise PermissionError("reflection principal does not match the coding lane")
        # Scope selectors and credentials are host-owned, not model input.
        return self._reflection.record(credential, self.workspace, "work", value)
