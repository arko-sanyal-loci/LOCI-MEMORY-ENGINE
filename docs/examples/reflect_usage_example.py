"""
Minimal end-to-end example showing how the build agent uses ReflectionEngine.
Wire this into the step-execution loop in your coding agent.
"""

from loci_engine import LociEngine
from loci_engine.thoughts import ThoughtSpectrum
from loci_engine.reflect import ReflectionEngine, TestResult, make_ollama_llm_fn


# ── Setup (once per session) ──────────────────────────────────────────────────

loci    = LociEngine("./agent_memory.sqlite3")
ts      = ThoughtSpectrum()
llm_fn  = make_ollama_llm_fn(model="qwen2.5-coder:14b")
reflect = ReflectionEngine(ts, llm_fn=llm_fn)


# ── Before a step: inject past lessons into the model's context ───────────────

step_type = "auth"

lesson_block = reflect.format_lessons_for_context(step_type)
if lesson_block:
    print("Injecting into model context:")
    print(lesson_block)
# → "Past lessons for step type 'auth':\n  1. [HOT 0.87] Use bcrypt work factor ≥ 12 ..."


# ── Run the step (your build agent does this) ─────────────────────────────────

contract = "Build JWT auth: POST /login returns {token}, GET /me is protected."
output   = "Wrote auth.py + middleware.py. 450 lines. Used bcrypt factor 10."

test_result = TestResult(
    total=12,
    passed=10,
    failed=2,
    failures=["test_expired_token: token still valid after 1s", "test_refresh: 500 error"],
    raw="FAILED tests/test_auth.py::test_expired_token\nFAILED tests/test_auth.py::test_refresh",
)


# ── After the step: reflect ───────────────────────────────────────────────────

thought = reflect.reflect(
    step_type="auth",
    contract=contract,
    output=output,
    test_result=test_result,
    goal_id="goal:build-facebook-clone",
)

print(f"\nThought stored [{thought.tier()} heat={thought.heat:.2f}]")
print(f"  Q1: {thought.what_did}")
print(f"  Q2: {thought.how_better}")
print(f"  Q3 (lesson): {thought.lesson}")
print(f"  Surprise: {thought.surprise:.2f}")
print(f"  Stats: {reflect.stats()}")


# ── Later: test runner calls crystallize when tests pass ──────────────────────

# This is called by the TEST RUNNER, not the model.
later_test_result = TestResult(total=12, passed=12, failed=0)

if later_test_result.all_passed():
    fact_id = reflect.crystallize(
        thought_id=thought.id,
        loci_engine=loci,
        test_outcome="pass",
        test_evidence="12/12 tests passed. All auth paths verified.",
    )
    if fact_id:
        print(f"\nLesson crystallized → permanent fact {fact_id}")
        print("Future build agents will recall this via CARD retrieval.")


# ── Stats ─────────────────────────────────────────────────────────────────────

print(f"\nFinal spectrum: {reflect.stats()}")
loci.close()
