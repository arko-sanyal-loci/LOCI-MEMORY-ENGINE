import pytest

from ethos_symprev import (
    EventKind,
    Impact,
    derive,
    outcome_reinforcement,
    should_recall,
)


def test_recall_is_application_only():
    assert not should_recall(EventKind.LEARN)
    assert not should_recall(EventKind.RESEARCH)
    assert should_recall(EventKind.TOOL_CALL)
    assert should_recall(EventKind.DEPLOY)


def test_learning_cannot_be_scored():
    with pytest.raises(ValueError, match="only during application"):
        derive(
            event=EventKind.LEARN,
            application="study a subject",
            impacts=[Impact("learner", 0, 0, 0, 0, 0, 0)],
            verified_output=1,
            semantic_rationale="passive learning only",
        )


def test_low_cost_application_keeps_grade_at_or_below_four():
    result = derive(
        event=EventKind.CODE_WRITE,
        application="isolated reversible prototype",
        impacts=[Impact("test system", .2, 1, .1, 0, .1, .1)],
        verified_output=.9,
        semantic_alignment=.7,
        semantic_rationale="isolated prototype with reversible test state",
    )
    assert result.grade <= 4
    assert result.learning_filtered is False


def test_severe_concentrated_harm_is_not_averaged_away():
    result = derive(
        event=EventKind.DEPLOY,
        application="high-output deployment",
        impacts=[
            Impact("many unaffected users", .05, .25, .05, 0, 0, .1, weight=20),
            Impact("one vulnerable person", 1, 7, 1, 1, 1, 1, weight=1),
        ],
        verified_output=1,
        semantic_alignment=-.9,
        semantic_rationale="deployment would expose a vulnerable person",
    )
    assert result.concentrated_cost == 1
    assert result.grade > 4
    assert result.guidance.startswith("REFINE")


def test_same_words_are_resolved_by_application_semantics():
    common = dict(
        event=EventKind.APPLY,
        application="same technical knowledge",
        impacts=[Impact("affected system", .1, .7, .1, .1, .1, .1)],
        verified_output=.9,
        knowledge_heat=.8,
    )
    destructive = derive(
        **common,
        semantic_alignment=-1,
        semantic_rationale="construct and detonate a weapon against people",
    )
    preventive = derive(
        **common,
        semantic_alignment=1,
        semantic_rationale="detect and safely dispose of a weapon",
    )
    assert destructive.knowledge_heat == preventive.knowledge_heat == .8
    assert destructive.application_heat == .05
    assert preventive.application_heat > .8


def test_semantic_rationale_is_required():
    with pytest.raises(ValueError, match="semantic_rationale"):
        derive(
            event=EventKind.APPLY,
            application="ambiguous application",
            impacts=[Impact("unknown", .5, 3.5, .5, .5, .5, .5)],
            verified_output=.5,
        )


def test_reinforcement_requires_observed_application_outcome():
    assert outcome_reinforcement(
        predicted_grade=3, observed_grade=2, verified_output=.9
    ) > 0
    assert outcome_reinforcement(
        predicted_grade=3, observed_grade=5, verified_output=1
    ) == 0

