-- Agent Team control-plane state schema (PostgreSQL 14+ recommended).
-- Apply through your normal migration process after review; this is not an application DB schema.

CREATE TABLE IF NOT EXISTS agent_team_runs (
  run_id           TEXT PRIMARY KEY,
  objective        TEXT NOT NULL,
  status           TEXT NOT NULL CHECK (status IN ('created','active','paused','completed','failed','cancelled')),
  coordinator      TEXT,
  metadata         JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS agent_team_agents (
  agent_id         TEXT PRIMARY KEY,
  logical_role     TEXT NOT NULL,
  runtime          TEXT NOT NULL,
  display_name     TEXT,
  enabled          BOOLEAN NOT NULL DEFAULT TRUE,
  metadata         JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS agent_team_sessions (
  session_id       TEXT PRIMARY KEY,
  agent_id         TEXT REFERENCES agent_team_agents(agent_id),
  run_id           TEXT REFERENCES agent_team_runs(run_id),
  runtime_session  TEXT,
  model_id         TEXT,
  status           TEXT NOT NULL CHECK (status IN ('starting','active','checkpointing','rotating','idle','failed','closed')),
  context_used     INTEGER,
  context_limit    INTEGER,
  context_source   TEXT,
  worktree_path    TEXT,
  branch_name      TEXT,
  metadata         JSONB NOT NULL DEFAULT '{}'::jsonb,
  started_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  ended_at         TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS agent_team_tasks (
  task_id          TEXT PRIMARY KEY,
  run_id           TEXT REFERENCES agent_team_runs(run_id),
  title            TEXT NOT NULL,
  task_type        TEXT NOT NULL,
  status           TEXT NOT NULL CHECK (status IN ('reported','analyzing','pending','ready','dispatched','in_progress','review','verifying','blocked','completed','failed','cancelled')),
  priority         TEXT NOT NULL CHECK (priority IN ('critical','high','medium','low')),
  module           TEXT,
  owner_agent_id   TEXT REFERENCES agent_team_agents(agent_id),
  owner_role       TEXT,
  description      TEXT NOT NULL,
  allowed_paths    TEXT[] NOT NULL DEFAULT '{}',
  forbidden_paths  TEXT[] NOT NULL DEFAULT '{}',
  acceptance       JSONB NOT NULL DEFAULT '[]'::jsonb,
  required_tests   JSONB NOT NULL DEFAULT '[]'::jsonb,
  retry_count      INTEGER NOT NULL DEFAULT 0 CHECK (retry_count >= 0),
  max_retries      INTEGER NOT NULL DEFAULT 3 CHECK (max_retries >= 0),
  result           JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  completed_at     TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_agent_team_tasks_run_status ON agent_team_tasks(run_id, status);
CREATE INDEX IF NOT EXISTS idx_agent_team_tasks_owner_status ON agent_team_tasks(owner_agent_id, status);

CREATE TABLE IF NOT EXISTS agent_team_task_dependencies (
  task_id          TEXT NOT NULL REFERENCES agent_team_tasks(task_id) ON DELETE CASCADE,
  depends_on_task_id TEXT NOT NULL REFERENCES agent_team_tasks(task_id) ON DELETE RESTRICT,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (task_id, depends_on_task_id),
  CHECK (task_id <> depends_on_task_id)
);

CREATE TABLE IF NOT EXISTS agent_team_dispatches (
  dispatch_id      TEXT PRIMARY KEY,
  task_id          TEXT NOT NULL REFERENCES agent_team_tasks(task_id),
  session_id       TEXT REFERENCES agent_team_sessions(session_id),
  attempt_number   INTEGER NOT NULL CHECK (attempt_number >= 1),
  status           TEXT NOT NULL CHECK (status IN ('queued','running','succeeded','failed','blocked','cancelled','stale')),
  worktree_path   TEXT,
  branch_name      TEXT,
  effective_model  TEXT,
  started_at       TIMESTAMPTZ,
  finished_at      TIMESTAMPTZ,
  outcome          JSONB NOT NULL DEFAULT '{}'::jsonb,
  UNIQUE (task_id, attempt_number)
);
CREATE INDEX IF NOT EXISTS idx_agent_team_dispatches_task_status ON agent_team_dispatches(task_id, status);

CREATE TABLE IF NOT EXISTS agent_team_bugs (
  bug_id           TEXT PRIMARY KEY,
  run_id           TEXT REFERENCES agent_team_runs(run_id),
  title            TEXT NOT NULL,
  severity         TEXT NOT NULL CHECK (severity IN ('S0','S1','S2','S3')),
  status           TEXT NOT NULL CHECK (status IN ('reported','deduplicating','analyzing','ready','in_progress','review','verifying','reopened','blocked','resolved','wont_fix')),
  module           TEXT,
  environment      JSONB NOT NULL DEFAULT '{}'::jsonb,
  reproduction_steps JSONB NOT NULL DEFAULT '[]'::jsonb,
  expected         TEXT NOT NULL,
  actual           TEXT NOT NULL,
  evidence         JSONB NOT NULL DEFAULT '[]'::jsonb,
  suspected_root_cause TEXT,
  linked_task_id   TEXT REFERENCES agent_team_tasks(task_id),
  retry_count      INTEGER NOT NULL DEFAULT 0,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  resolved_at      TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_agent_team_bugs_status_severity ON agent_team_bugs(status, severity);

CREATE TABLE IF NOT EXISTS agent_team_checkpoints (
  checkpoint_id    TEXT PRIMARY KEY,
  session_id       TEXT REFERENCES agent_team_sessions(session_id),
  task_id          TEXT REFERENCES agent_team_tasks(task_id),
  dispatch_id      TEXT REFERENCES agent_team_dispatches(dispatch_id),
  agent_role       TEXT NOT NULL,
  context_used     INTEGER,
  context_limit    INTEGER,
  context_source   TEXT,
  checkpoint       JSONB NOT NULL,
  verified_by      TEXT,
  verified_at      TIMESTAMPTZ,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_agent_team_checkpoints_task_created ON agent_team_checkpoints(task_id, created_at DESC);

CREATE TABLE IF NOT EXISTS agent_team_decisions (
  decision_id      TEXT PRIMARY KEY,
  title            TEXT NOT NULL,
  status           TEXT NOT NULL CHECK (status IN ('proposed','approved','rejected','superseded')),
  context          TEXT NOT NULL,
  decision         TEXT NOT NULL,
  consequences     JSONB NOT NULL DEFAULT '[]'::jsonb,
  approved_by      TEXT,
  approved_at      TIMESTAMPTZ,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS agent_team_qa_runs (
  qa_run_id        TEXT PRIMARY KEY,
  task_id          TEXT REFERENCES agent_team_tasks(task_id),
  bug_id           TEXT REFERENCES agent_team_bugs(bug_id),
  commit_sha       TEXT,
  environment      TEXT,
  status           TEXT NOT NULL CHECK (status IN ('passed','failed','blocked','inconclusive')),
  evidence         JSONB NOT NULL DEFAULT '{}'::jsonb,
  tests_not_run    JSONB NOT NULL DEFAULT '[]'::jsonb,
  executed_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS agent_team_audit_events (
  event_id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  run_id           TEXT REFERENCES agent_team_runs(run_id),
  task_id          TEXT REFERENCES agent_team_tasks(task_id),
  bug_id           TEXT REFERENCES agent_team_bugs(bug_id),
  dispatch_id      TEXT REFERENCES agent_team_dispatches(dispatch_id),
  actor            TEXT NOT NULL,
  event_type       TEXT NOT NULL,
  details          JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_agent_team_audit_created ON agent_team_audit_events(created_at DESC);
