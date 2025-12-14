# RPBO — Research Project Backend Orchestrator
Django + DRF + Celery backend that manages multiple research projects, tracks datasets + model versions, orchestrates pipeline runs, and links outputs to deliverables with an audit trail.

This revision **explicitly uses RabbitMQ + Celery for job execution** and **Kafka for domain/integration events**.

---

## 1) Goals
- Provide **multi-project** backend governance: projects, partners, users, roles.
- Ensure **traceability**: every run knows dataset version + model version + pipeline version + runtime parameters.
- Orchestrate **pipelines**: async execution, step-by-step status, logs, artifacts.
- Support **deliverables**: attach evidence (pipeline runs + generated reports) for EU-style reporting.
- Provide **event-driven integration** via Kafka so other services can subscribe to run/dataset/model lifecycle events.

## 2) Non-Goals
- No ML training.
- No UI (optional minimal Django admin).
- No real-time streaming analytics in MVP (Kafka events are emitted; analytics consumers are out of scope).

---

## 3) Tech Stack
- Python 3.12+
- Django 5.x
- Django REST Framework
- PostgreSQL 15+
- **Celery** (task orchestration)
- **RabbitMQ** (Celery broker; work queue)
- **Kafka** (domain/integration event bus)
- Storage: local filesystem in dev; S3-compatible in prod (optional)
- Auth: JWT (preferred) or DRF token auth; per-project RBAC
- Observability: structured JSON logs; basic health/ready endpoints

---

## 4) Architecture Overview
### 4.1 Core components
- **API service (Django/DRF)**
  - Owns domain models, validation, RBAC, and orchestration endpoints.
  - Emits Kafka events for state changes.
- **Worker service (Celery)**
  - Executes pipeline steps asynchronously.
  - Uses RabbitMQ as broker.
  - Writes step status + artifacts back to Postgres and storage.
- **Kafka (events)**
  - Append-only event stream for cross-service integration and replay.
  - RPBO produces events; other systems may consume.
- **RabbitMQ (jobs)**
  - Work queue for Celery tasks: reliable execution, retries, DLQ.

### 4.2 Key design principle
- **RabbitMQ = “do work”** (commands/jobs)
- **Kafka = “something happened”** (events)

---

## 5) Domain Model (Entities)
### 5.1 Project & Access
- Project
  - id (uuid)
  - key (slug, unique)
  - name
  - description
  - created_at, updated_at
- PartnerOrg
  - id (uuid)
  - name
  - country (optional)
- ProjectPartner (M2M)
  - project_id
  - partner_id
  - role (lead, contributor, observer)
- ProjectMembership
  - project_id
  - user_id
  - role: OWNER | TECH_LEAD | ENGINEER | ANALYST | PARTNER_READONLY
  - active (bool)

### 5.2 Assets
- Dataset
  - id (uuid)
  - project_id (FK)
  - name
  - description
  - created_by, created_at
- DatasetVersion
  - id (uuid)
  - dataset_id (FK)
  - version_tag (string, e.g. "v1.3")
  - content_hash (sha256)
  - source_type (UPLOAD | URL | PARTNER_PUSH)
  - source_ref (url/path)
  - schema_json (json)
  - validation_status (PENDING | VALID | INVALID)
  - validation_report (json)
  - created_at

- Model
  - id (uuid)
  - project_id
  - name
  - kind (INFERENCE_API | PYTHON_PACKAGE | CONTAINER | OTHER)
  - owner (partner/team)
  - description
- ModelVersion
  - id (uuid)
  - model_id
  - version_tag (e.g. "2.1.0")
  - artifact_ref (url/path/container-image)
  - input_schema_json (json)
  - output_schema_json (json)
  - created_at
  - status (ACTIVE | DEPRECATED)

### 5.3 Pipelines & Runs
- Pipeline
  - id (uuid)
  - project_id
  - name
  - description
  - is_active (bool)
  - created_at
- PipelineVersion
  - id (uuid)
  - pipeline_id
  - version_tag (e.g. "2025-12-01")
  - config_json (json)
  - created_at

- PipelineRun
  - id (uuid)
  - project_id
  - pipeline_version_id
  - dataset_version_id (nullable)
  - model_version_id (nullable)
  - status: QUEUED | RUNNING | SUCCEEDED | FAILED | CANCELLED
  - triggered_by (user)
  - started_at, finished_at
  - parameters_json (json)
  - run_hash (sha256)
  - error_summary (text)

- PipelineStepRun
  - id (uuid)
  - pipeline_run_id
  - step_index (int)
  - step_type (INGEST | VALIDATE | INFER | POSTPROCESS | REPORT | CUSTOM)
  - name
  - status: QUEUED | RUNNING | SUCCEEDED | FAILED | SKIPPED
  - started_at, finished_at
  - input_ref (json)
  - output_ref (json)
  - logs_ref (json)
  - error_detail (text)

### 5.4 Artifacts & Deliverables
- Artifact
  - id (uuid)
  - project_id
  - kind (FILE | JSON | METRICS | OTHER)
  - storage_uri (string)
  - content_hash (sha256)
  - content_type (mime)
  - size_bytes
  - created_at
  - created_by
- StepArtifactLink
  - step_run_id
  - artifact_id
  - direction (INPUT | OUTPUT)

- Deliverable
  - id (uuid)
  - project_id
  - code (string, e.g. "D3.2")
  - title
  - due_date (date)
  - status (DRAFT | READY | SUBMITTED)
  - description
  - created_at
- DeliverableEvidence
  - deliverable_id
  - pipeline_run_id (nullable)
  - artifact_id (nullable)
  - note (text)
  - created_at

### 5.5 Audit
- AuditEvent (append-only)
  - id (uuid)
  - project_id
  - actor_user (nullable)
  - event_type
  - entity_type
  - entity_id
  - payload_json
  - created_at

---

## 6) Permissions / RBAC
- OWNER: manage project + memberships + everything
- TECH_LEAD: manage pipelines, runs, assets, deliverables
- ENGINEER: manage assets + runs
- ANALYST: read assets + runs + deliverables, create evidence notes
- PARTNER_READONLY: read-only

Rule: every API request is scoped to a `project_key` and membership checked.

---

## 7) API (DRF) — Endpoints
Base: `/api/v1/`

### 7.1 Auth
- POST `/auth/token/` (JWT) or DRF token endpoints
- GET `/me/`

### 7.2 Projects
- GET `/projects/`
- POST `/projects/` (OWNER)
- GET `/projects/{project_key}/`

### 7.3 Memberships
- GET `/projects/{project_key}/memberships/`
- POST `/projects/{project_key}/memberships/` (OWNER)
- PATCH `/projects/{project_key}/memberships/{id}/` (OWNER)

### 7.4 Datasets
- GET `/projects/{project_key}/datasets/`
- POST `/projects/{project_key}/datasets/`
- POST `/projects/{project_key}/datasets/{dataset_id}/versions/`
- GET `/projects/{project_key}/datasets/{dataset_id}/versions/`
- POST `/projects/{project_key}/dataset-versions/{version_id}/validate/` (enqueues Celery validation job)

### 7.5 Models
- GET `/projects/{project_key}/models/`
- POST `/projects/{project_key}/models/`
- POST `/projects/{project_key}/models/{model_id}/versions/`
- GET `/projects/{project_key}/models/{model_id}/versions/`

### 7.6 Pipelines
- GET `/projects/{project_key}/pipelines/`
- POST `/projects/{project_key}/pipelines/`
- POST `/projects/{project_key}/pipelines/{pipeline_id}/versions/`
- GET `/projects/{project_key}/pipelines/{pipeline_id}/versions/`

### 7.7 Runs
- POST `/projects/{project_key}/pipeline-runs/`
  - body: pipeline_version_id, dataset_version_id?, model_version_id?, parameters_json?
  - returns: run id, status QUEUED
- GET `/projects/{project_key}/pipeline-runs/`
- GET `/projects/{project_key}/pipeline-runs/{run_id}/`
- POST `/projects/{project_key}/pipeline-runs/{run_id}/cancel/`
- GET `/projects/{project_key}/pipeline-runs/{run_id}/steps/`

### 7.8 Artifacts
- GET `/projects/{project_key}/artifacts/`
- GET `/projects/{project_key}/artifacts/{artifact_id}/`
- (Optional) POST `/projects/{project_key}/artifacts/upload/`

### 7.9 Deliverables
- GET `/projects/{project_key}/deliverables/`
- POST `/projects/{project_key}/deliverables/`
- POST `/projects/{project_key}/deliverables/{deliverable_id}/evidence/`
- GET `/projects/{project_key}/deliverables/{deliverable_id}/evidence/`

### 7.10 Health
- GET `/health/`
- GET `/ready/` (checks DB + RabbitMQ connectivity + Kafka connectivity)

---

## 8) Pipeline Execution (Celery + RabbitMQ)
### 8.1 PipelineVersion.config_json schema
Example:
```json
{
  "steps": [
    {"type": "INGEST", "name": "Ingest dataset", "params": {"mode": "copy"}},
    {"type": "VALIDATE", "name": "Validate schema", "params": {"schema_source": "dataset_version"}},
    {"type": "INFER", "name": "Run inference", "params": {"timeout_s": 60}},
    {"type": "POSTPROCESS", "name": "Compute metrics", "params": {"metrics": ["count", "distribution"]}},
    {"type": "REPORT", "name": "Generate report", "params": {"format": "json"}}
  ]
}
```

### 8.2 Execution rules
- Creating a PipelineRun:
  1. Persist run with status `QUEUED`
  2. Emit Kafka event `pipeline.run.queued`
  3. Enqueue Celery orchestration task `pipelines.run.execute(run_id)` via RabbitMQ

- Orchestration task performs:
  - mark run `RUNNING`; set `started_at`
  - create step runs in `QUEUED`
  - execute steps sequentially (default) using Celery primitives (chain/group as needed)
  - on step success: store outputs as Artifacts; update step
  - on failure: mark step FAILED; mark run FAILED; stop scheduling remaining steps
  - on completion: mark run SUCCEEDED; set `finished_at`

### 8.3 Retries & DLQ
- Step tasks have bounded retries with exponential backoff.
- Permanent failures are routed to a dead-letter queue via RabbitMQ policy (or Celery’s failed task handling).

### 8.4 Cancellation
- Cancel endpoint marks run `CANCELLED` and emits `pipeline.run.cancel_requested`.
- Worker checks cancellation flag before starting each step (cooperative cancellation).
- If a step is currently executing, cancellation is best-effort.

### 8.5 Idempotency
- `run_hash` computed from (pipeline_version_id, dataset_version_id, model_version_id, parameters_json canonicalized).
- Default policy: refuse identical run unless `force=true`.

---

## 9) Kafka Eventing (Integration Bus)
### 9.1 Topics
Use one of these patterns:
- **Single topic per domain** (recommended for MVP):
  - `rpbo.pipeline`
  - `rpbo.asset`
  - `rpbo.deliverable`

Or:
- **Topic per event type** (more overhead; not recommended initially)

### 9.2 Message format
- JSON payloads with consistent envelope:
```json
{
  "event_id": "uuid",
  "event_type": "pipeline.run.succeeded",
  "occurred_at": "2025-12-12T18:00:00Z",
  "project_key": "secure-ai",
  "entity": {"type": "PipelineRun", "id": "uuid"},
  "data": {"status": "SUCCEEDED", "run_hash": "..."}
}
```

### 9.3 Emitted events (minimum)
**Assets**
- `dataset.version.created`
- `dataset.version.validated`
- `model.version.created`

**Pipelines/Runs**
- `pipeline.run.queued`
- `pipeline.run.started`
- `pipeline.step.started`
- `pipeline.step.succeeded`
- `pipeline.step.failed`
- `pipeline.run.succeeded`
- `pipeline.run.failed`
- `pipeline.run.cancel_requested`
- `pipeline.run.cancelled`

**Deliverables**
- `deliverable.created`
- `deliverable.evidence.added`
- `deliverable.status.changed`

### 9.4 Ordering & keys
- Produce with Kafka key = `project_key` or `pipeline_run_id` to preserve ordering per run.

### 9.5 Outbox pattern (recommended)
To avoid “DB commit succeeded but Kafka publish failed”:
- Write event records to a DB `outbox_event` table in the same transaction
- A Celery periodic task publishes outbox events to Kafka and marks them sent

(Implement minimal outbox in MVP if time allows; otherwise publish directly and accept risk.)

---

## 10) Storage
- Dev: store artifacts under `./var/artifacts/{project_key}/{artifact_id}/...`
- Hash all stored files (sha256) and record.
- Future: swap to S3 via storage backend.

---

## 11) Logging
- JSON structured logs for API and worker.
- Correlation fields:
  - `request_id` for API
  - `run_id`, `step_run_id` for worker
- Persist step logs reference (file path or artifact).

---

## 12) Repo / App Structure
- `config/` (settings, urls, celery app)
- `apps/`
  - `core/` (health, base models, utilities)
  - `projects/` (projects, partners, memberships)
  - `assets/` (datasets/models + versions)
  - `pipelines/` (pipelines, versions, runs, step runs)
  - `artifacts/` (artifact storage + links)
  - `deliverables/`
  - `audit/`
  - `events/` (Kafka producer + outbox)
- `services/` (business logic)
- `tasks/` (Celery tasks)

---

## 13) Dev Setup
### 13.1 Docker Compose services
- postgres
- rabbitmq
- kafka (+ zookeeper or kraft mode)
- api
- worker

### 13.2 Commands
- `python manage.py migrate`
- `python manage.py createsuperuser`
- `celery -A config worker -l INFO`
- `python manage.py runserver`

---

## 14) Seed Data / Demo Flow (must work)
1. Create Project `secure-ai`
2. Create Dataset + DatasetVersion (upload or URL ref)
3. Create Model + ModelVersion
4. Create Pipeline + PipelineVersion with 3–5 steps
5. Trigger PipelineRun
6. Observe:
   - run status transitions
   - step runs
   - artifacts produced
   - Kafka events emitted
7. Create Deliverable `D3.2`, attach evidence = pipeline run

---

## 15) Minimal Step Implementations (No external ML required)
- INGEST: copy referenced file or store JSON blob
- VALIDATE: validate JSON against schema_json (`jsonschema`)
- INFER: dummy inference (transform input JSON -> output JSON) while treating it as an external boundary
- POSTPROCESS: compute simple metrics (counts, distributions)
- REPORT: generate JSON report artifact (optional PDF later)

---

## 16) Testing
Testing is part of the product: it proves multi-project RBAC, execution semantics, and event emission.

### 16.1 Test stack
- `pytest`, `pytest-django`
- `factory_boy` (recommended) for factories
- `freezegun` (optional) for time-sensitive assertions

### 16.2 Test pyramid
#### A) Unit tests (fast; most of the suite)
Goal: validate domain rules without RabbitMQ/Kafka.

Cover:
- **RBAC + scoping**
  - user cannot access resources for another `project_key`
  - role matrix: TECH_LEAD can create pipeline versions; ANALYST cannot
- **run_hash determinism**
  - canonicalize `parameters_json` so ordering doesn’t change hash
  - change in pipeline_version/dataset_version/model_version changes hash
- **pipeline config validation**
  - unknown step types rejected
  - required params enforced per step type
- **state transitions**
  - QUEUED → RUNNING → SUCCEEDED
  - step failure marks run FAILED and prevents scheduling later steps
- **artifact hashing**
  - stored content hash matches recorded hash
- **outbox events (if using outbox)**
  - state changes create outbox rows in the same DB transaction

#### B) API tests (DRF)
Goal: verify endpoint behavior + permissions.

Cover:
- POST `/projects/{project_key}/pipeline-runs/` creates a run and queues execution
- GET `/pipeline-runs/{run_id}/` only for project members
- Cancel endpoint sets CANCELLED and emits the proper event (outbox row or producer call)

#### C) Worker integration tests (Celery execution semantics)
Goal: validate the pipeline executes end-to-end.

Run most integration tests in **Celery eager mode**:
- set `CELERY_TASK_ALWAYS_EAGER=True`
- set `CELERY_TASK_EAGER_PROPAGATES=True`

Assertions:
- step runs created in correct order
- terminal statuses consistent
- artifacts created and linked
- audit events written
- Kafka events emitted (via outbox rows or mocked producer)

#### D) Broker/Kafka smoke tests (optional but high-signal)
Goal: prove wiring in a real environment.

Run a small number of tests using docker-compose with:
- Postgres
- RabbitMQ
- Kafka
- API + Worker

Assertions:
- a run completes successfully under real broker
- at least one Kafka event is produced with correct envelope

### 16.3 Kafka testing strategy
- Unit test the **producer wrapper**: topic selection, keying, and envelope shape.
- Unit test **outbox publisher** (if used): unsent rows published then marked sent.
- Keep full Kafka integration tests minimal (1–2 smoke tests) to reduce flakiness.

### 16.4 Invariants to assert in any end-to-end test
- `PipelineRun.status` reaches a terminal state
- no `PipelineStepRun` remains RUNNING after run terminal state
- artifacts exist and are linked via `StepArtifactLink`
- audit events exist for run started/finished
- event emission recorded (outbox rows) or producer called with expected event types

### 16.5 Suggested test layout
- `tests/unit/`
  - `test_rbac.py`
  - `test_run_hash.py`
  - `test_pipeline_config_validation.py`
  - `test_state_machine.py`
  - `test_outbox.py`
- `tests/api/`
  - `test_runs_endpoints.py`
  - `test_assets_endpoints.py`
- `tests/integration/`
  - `test_run_eager_end_to_end.py`
- `tests/smoke/` (optional)
  - `test_real_rabbit_kafka.py`

## 17) Acceptance Criteria (Definition of Done)
- Can create project and membership roles.
- Can register dataset/model versions.
- Can define pipeline version with steps.
- Can trigger pipeline run and see step-by-step status.
- Produces at least 2 artifacts per run (e.g. output + report).
- Can link pipeline run + artifact as deliverable evidence.
- Audit events recorded for run start/finish and asset creation.
- Kafka events emitted for run lifecycle (queued/started/succeeded/failed).
- RabbitMQ-backed Celery worker executes tasks reliably.

---

## 18) Nice-to-Haves (Phase 2)
- Project creation policy (optional hardening):
  - Restrict who can create projects (e.g. staff-only, allowlist/group-based, or invite-only flow).
  - Keep MVP permissive: any authenticated user may create a project and becomes OWNER by default.
- S3 storage backend
- OpenAPI schema + client generation
- Rate limiting for partner endpoints
- Signed artifact download URLs
- Workflow visualization endpoint
- Replace dummy INFER with external inference adapter(s)

