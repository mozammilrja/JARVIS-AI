-- Phase 8: workflow run inputs, lookup indexes, one scheduler row per system job / workflow,
-- and installed-plugin provenance (PLUG-001..003).
ALTER TABLE workflow_runs ADD COLUMN input_json TEXT NOT NULL DEFAULT '{}';
CREATE INDEX idx_step_runs_run ON workflow_step_runs(workflow_run_id, step_id);
CREATE INDEX idx_workflow_runs_wf ON workflow_runs(workflow_id, started_at DESC);
CREATE UNIQUE INDEX idx_sched_jobs_system ON scheduled_jobs(job_type) WHERE workflow_id IS NULL;
CREATE UNIQUE INDEX idx_sched_jobs_workflow ON scheduled_jobs(workflow_id) WHERE workflow_id IS NOT NULL;
ALTER TABLE plugins ADD COLUMN install_path TEXT NOT NULL DEFAULT '';
ALTER TABLE plugins ADD COLUMN publisher_fingerprint TEXT NOT NULL DEFAULT '';
ALTER TABLE plugins ADD COLUMN manifest_sha256 TEXT NOT NULL DEFAULT '';
ALTER TABLE plugins ADD COLUMN updated_at TEXT;
