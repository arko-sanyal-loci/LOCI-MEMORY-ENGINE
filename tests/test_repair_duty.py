from dataclasses import replace
from datetime import date
import unittest

from loci_engine.repair_duty import NextStep, Observation, RepairReview


DAY = date(2026, 12, 5)


class RepairDutyTests(unittest.TestCase):
    def setUp(self):
        self.observed = Observation('psychological', 'sleep_minutes_lost', 'minutes',
                                    'self_report', DAY, DAY, 90, 'report-1')
        self.review = RepairReview('arc-instance-1', 'substantiated', False, 'granted',
                                   (self.observed,), 'consent-1')

    def test_observation_counts_are_bounded_and_explicit(self):
        for kwargs in ({'value': True}, {'value': -1}, {'value': 1441},
                       {'value': 1.5}, {'evidence_ref': None}, {'unit': 'score'},
                       {'end': date(2026, 12, 4)}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                replace(self.observed, **kwargs)

    def test_unknown_is_not_zero(self):
        with self.assertRaises(ValueError):
            replace(self.observed, basis='unknown', value=0, evidence_ref=None)
        self.assertIsNone(replace(self.observed, basis='unknown', value=None,
                                  evidence_ref=None).value)

    def test_urgent_containment_does_not_clear_declined_consent(self):
        r = replace(self.review, urgent=True, consent='declined')
        self.assertEqual(r.next_step, NextStep.CONTAIN)
        self.assertEqual(replace(r, urgent=False).next_step, NextStep.HOLD)

    def test_reported_impact_no_causal_assumption(self):
        self.assertEqual(replace(self.review, causal_status='reported').next_step,
                         NextStep.REVIEW)

    def test_unknown_and_withdrawn_consent_are_distinct(self):
        self.assertEqual(replace(self.review, consent='unknown').next_step, NextStep.ASK)
        self.assertEqual(replace(self.review, consent='withdrawn').next_step, NextStep.HOLD)
        with self.assertRaises(ValueError):
            replace(self.review, consent_ref=None)

    def test_apology_or_handoff_is_not_closure(self):
        self.assertEqual(self.review.next_step, NextStep.REPAIR)
        self.assertEqual(replace(self.review, action_ref='apology').next_step, NextStep.VERIFY)

    def test_verified_closure_needs_distinct_evidence_and_no_residual(self):
        closed = replace(self.review, action_ref='repair-1', verification_ref='verified-1',
                         closure_ref='affected-person-1', unresolved=False)
        self.assertEqual(closed.next_step, NextStep.CLOSED)
        self.assertEqual(replace(closed, unresolved=True).next_step, NextStep.VERIFY)
        self.assertEqual(replace(closed, closure_ref='verified-1').next_step, NextStep.VERIFY)
        self.assertEqual(replace(closed, consent='withdrawn').next_step, NextStep.HOLD)
        missing = replace(self.observed, basis='unknown', value=None, evidence_ref=None)
        self.assertEqual(replace(closed, observations=(missing,)).next_step, NextStep.VERIFY)
