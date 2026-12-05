-- loci_engine/thoughts_schema.sql
-- Additive migration — append this to the existing schema.sql or run standalone.
-- Paper 03: A Separate, Fast-Decaying Memory Spectrum for a System's Own Thoughts.
--
-- Note: ThoughtSpectrum is currently in-process (Python dict).
-- This schema is for a future persisted variant — wire it in when you need
-- thoughts to survive process restarts (e.g. long build sessions on NVMe tier).

CREATE TABLE IF NOT EXISTS thoughts (
    id                   TEXT PRIMARY KEY,
    step_type            TEXT NOT NULL,
    goal_id              TEXT,                      -- FK to goals table (future)

    -- Three questions
    what_did             TEXT NOT NULL DEFAULT '',
    how_better           TEXT NOT NULL DEFAULT '',
    lesson               TEXT NOT NULL DEFAULT '',

    -- Paper 02 surprise signal
    surprise             REAL NOT NULL DEFAULT 0.5, -- [0,1]

    -- Heat (Paper 03 fast-decaying spectrum)
    heat                 REAL NOT NULL DEFAULT 0.9, -- (0,1) open interval
    lambda_per_hour      REAL NOT NULL DEFAULT 0.173, -- ln(2)/4 ≈ 4-hour half-life
    refs                 INTEGER NOT NULL DEFAULT 0,
    created_at           REAL NOT NULL,             -- unix timestamp
    last_decayed_at      REAL NOT NULL,

    -- Crystallization gate (Paper 03 invariant: external outcome only)
    crystallized         INTEGER NOT NULL DEFAULT 0, -- 0=live, 1=promoted
    crystallized_at      REAL,
    crystallized_fact_id TEXT,                       -- FK to qsymprev
    test_outcome         TEXT,                       -- 'pass'|'fail'|'partial'
    test_evidence        TEXT                        -- raw test output snippet (<=500 chars)
);

-- Fast lookup: recall lessons by step_type, ordered by heat
CREATE INDEX IF NOT EXISTS idx_thoughts_step_heat
    ON thoughts (step_type, crystallized, heat DESC);

-- Fast lookup: find all live (non-crystallized) thoughts for decay sweep
CREATE INDEX IF NOT EXISTS idx_thoughts_live
    ON thoughts (crystallized, last_decayed_at);
