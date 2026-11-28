"""Consent-gated bridge from live turn lifecycle events to the LOCI RAG journal.

The adapter never accepts or stores prompt, completion, transcript, audio, or
video payloads. A trusted local feature extractor supplies categorical values
only when a turn completes; the journal performs final token validation.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Any, Protocol


class Journal(Protocol):
    def consent_status(self) -> dict[str, dict[str, Any]]: ...
    def append_features(
        self, scope: str, features: dict[str, str | int | float | bool], *,
        source: str, occurred_at: float | None = None,
    ) -> dict[str, Any]: ...


@dataclass
class _Turn:
    delta_count: int = 0


class ConversationStreamAdapter:
    """Consume started/delta/completed/cancelled events without retaining text."""

    def __init__(self, journal: Journal, *, scope: str = "user", dedupe_limit: int = 4096):
        if scope not in {"user", "environment"}:
            raise ValueError("scope must be user or environment")
        if dedupe_limit < 1:
            raise ValueError("dedupe_limit must be positive")
        self._journal = journal
        self._scope = scope
        self._active: dict[tuple[str, str], _Turn] = {}
        self._recent_order: deque[tuple[str, str, str]] = deque()
        self._recent: set[tuple[str, str, str]] = set()
        self._dedupe_limit = dedupe_limit

    @staticmethod
    def _identity(event: dict[str, Any]) -> tuple[str, str] | None:
        conversation_id, turn_id = event.get("conversation_id"), event.get("turn_id")
        if not isinstance(conversation_id, str) or not conversation_id or len(conversation_id) > 128:
            return None
        if not isinstance(turn_id, str) or not turn_id or len(turn_id) > 128:
            return None
        return conversation_id, turn_id

    def _remember(self, key: tuple[str, str], event_id: str) -> bool:
        dedupe_key = (key[0], key[1], event_id)
        if dedupe_key in self._recent:
            return False
        self._recent.add(dedupe_key)
        self._recent_order.append(dedupe_key)
        if len(self._recent_order) > self._dedupe_limit:
            self._recent.discard(self._recent_order.popleft())
        return True

    def accept(self, event: dict[str, Any]) -> dict[str, Any]:
        """Process a lifecycle event. Only completed-turn categories reach LOCI.

        Delta bodies are ignored, even when supplied by the caller. This lets a
        provider adapter forward raw deltas without accidentally journaling them.
        """
        if not isinstance(event, dict):
            return {"status": "ignored"}
        kind = event.get("type")
        key = self._identity(event)
        if key is None or kind not in {"turn_started", "turn_delta", "turn_completed", "turn_cancelled"}:
            return {"status": "ignored"}
        if kind == "turn_started":
            self._active[key] = _Turn()
            return {"status": "started"}
        turn = self._active.get(key)
        if turn is None:
            return {"status": "ignored"}
        if kind == "turn_delta":
            turn.delta_count += 1
            return {"status": "streaming", "delta_count": turn.delta_count}
        self._active.pop(key, None)
        if kind == "turn_cancelled":
            return {"status": "cancelled", "journaled": False}

        event_id = event.get("event_id")
        if not isinstance(event_id, str) or not event_id or len(event_id) > 128:
            return {"status": "ignored", "journaled": False}
        if not self._remember(key, event_id):
            return {"status": "duplicate", "journaled": False}
        status = self._journal.consent_status().get(self._scope, {})
        if not status.get("granted", False):
            return {"status": "consent_required", "journaled": False}
        features = event.get("derived_features")
        if not isinstance(features, dict) or not features:
            return {"status": "no_features", "journaled": False}
        occurred_at = event.get("occurred_at")
        if occurred_at is not None and not isinstance(occurred_at, (int, float)):
            return {"status": "ignored", "journaled": False}
        record = self._journal.append_features(
            self._scope, features, source="conversation_stream", occurred_at=occurred_at
        )
        return {"status": "journaled", "event_hash": record.get("event_hash")}

    def discard_all(self) -> None:
        """Forget in-flight turn counters and in-process dedupe state."""
        self._active.clear()
        self._recent.clear()
        self._recent_order.clear()
