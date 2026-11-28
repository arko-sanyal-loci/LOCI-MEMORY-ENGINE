# Direct conversation stream adapter

The adapter accepts lifecycle events (`turn_started`, `turn_delta`, `turn_completed`, `turn_cancelled`) and forwards only already-derived categorical features from a completed turn to `RagAppendixJournal.append_features()`.

- Consent is read for the requested `user` or `environment` scope before any journal write. Consent off means discard.
- Delta text, prompts, transcript bodies, audio and video fields are ignored and never stored.
- Canceled and empty turns are discarded. A bounded in-process event-ID cache prevents duplicate completion writes during one process lifetime.
- Feature extraction is deliberately outside this adapter; callers must keep it local and send only short categories accepted by the journal's token validator.
- The journal already provides append-only, hash-chained persistence and consent-version handling. The adapter does not weaken or bypass those rules.

Run the focused tests with `python -m unittest discover -s tests` from the repository root after copying the module and test.
