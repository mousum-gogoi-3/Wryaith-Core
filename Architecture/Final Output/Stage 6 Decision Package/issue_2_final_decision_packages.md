# Wryaith — Issue #2 Final Decision Packages (#2A, #2B, #2C, #2D)

**Date:** 29 November 2026  
**Status:** **PROPOSED** (For Explicit User Decision — NOT APPROVED)

---

## 1. Issue #2A — Logical Attempt Identity (`DEC-2A` — `PROPOSED`)
- **Recommended Design:** Independent `scan_attempts` / `attempt_id UUID` + `attempt_number` (`scan_jobs 1:N scan_attempts 1:N worker_leases` and `scan_attempts 1:N scanner_stage_results/findings`), decoupled from `worker_leases.lease_id`.
- **Rejected Alternative:** Tying `attempt_id = lease_id` (`REJECTED` in Stage 4/5).
- **Remaining Risks:** Stage-level partial retry within one attempt (`DEFERRED` for V1; V1 retries full attempt on lease expiry); display policy for superseded `LOW`/`MEDIUM` findings from failed attempts.

---

## 2. Issue #2B — Required vs. Optional Scanner-Stage Policy (`DEC-2B` — `PROPOSED` + User Choice Required)

### Approved Stack vs. `REQUIRED` for `BENIGN`
- **Approved in V1 Detection Stack:** `ClamAV` (**APPROVED**), `YARA` (**APPROVED**), `XGBoost` (**APPROVED** — user explicitly approved XGBoost training, evaluation pipeline, and V1 integration via `"For Wryaith, my XGBoost decision is: train."`).
- **XGBoost Stage Requirement Status (`UNDECIDED`):** Approval to train and integrate XGBoost into V1 does **NOT** make XGBoost `REQUIRED` for every scan. Its `REQUIRED` vs. `OPTIONAL` status in `DEC-2B` remains explicitly **`UNDECIDED`** until the user selects Profile A, B, or C below.
- **Not in V1 Required Detection Set:** `Qwen3 8B` (**APPROVED** as AI Investigator only — **never** a detection engine), `LightGBM` (**DEFERRED**), `Isolation Forest` (**PROPOSED** only).
- **XGBoost Architectural Consequences (`APPROVED` Training/Integration; `PROPOSED`/`NEEDS DECISION` Details):**
  - *Dataset & Provenance:* Malware and benign dataset preparation with documented provenance and licensing (`PROPOSED` / `NEEDS DECISION`).
  - *Feature Engineering & Versioning:* Feature extraction with explicit `feature_schema_version` compatibility checks between training and inference (`PROPOSED`).
  - *Data Split:* Strict separation of training, validation, and independent test sets with zero sample/leakage overlap (`APPROVED` principle per PRD §7.3).
  - *Evaluation Metrics:* Precision, recall, false-positive rate (FPR), and false-negative rate (FNR) evaluated separately (`APPROVED` principle per PRD §7.3; exact acceptance thresholds `NEEDS DECISION` — do not invent figures).
  - *Artifact & Lifecycle Management:* `joblib` model persistence with `model_versions` registry, activation, and rollback (`PROPOSED`).
  - *Inference & Resources:* Integration with the shared Security Intelligence Engine (`APPROVED`), subject to CPU, RAM, and inference-time resource budgeting (`PROVISIONAL` / `NEEDS DECISION`).
  - *Evidence Separation:* ML `raw_score` stays in `detection_data` (never mislabeled as calibrated `confidence` without calibration), and a model prediction alone is **not** automatically confirmed `MALICIOUS` evidence (`APPROVED` per PRD §5.5 & Issue #6A).
- **Policy Mechanism (`PROPOSED`):** **Hybrid immutable versioned policy snapshot** (`policy_id`, `policy_version`, and resolved `required_engines[]` / `optional_engines[]` JSONB snapshotted on `scan_jobs` at `ACCEPTED`). Retries inherit the original snapshot. `REQUIRED` `SKIPPED`/`UNAVAILABLE`/`FAILED`/`TIMED_OUT` **always** blocks `BENIGN`.

### Three Candidate V1 Policy Profiles (User Must Choose — Do Not Invent)

| Profile | `REQUIRED` Engines | `OPTIONAL` Engines | Detection Coverage | Completeness & Availability Implications | Local Resource Impact | `BENIGN` if an Engine Unavailable? |
|---|---|---|---|---|---|---|
| **Profile A** | `ClamAV`, `YARA`, `XGBoost` | *(none)* | Highest (signatures + rules + ML all mandatory) | If XGBoost model fails/unavailable, **no file can receive `BENIGN`** (`FAILED`/`PARTIAL`/`UNKNOWN`) | Highest (all 3 must run on every file) | **No** (any of the 3 down blocks `BENIGN`) |
| **Profile B** | `ClamAV`, `YARA` | `XGBoost` | Deterministic signatures + rules mandatory; ML enriches when healthy | If `XGBoost` is unavailable/times out, `COMPLETE` + `BENIGN` can still be issued if ClamAV & YARA succeed; ClamAV or YARA down blocks `BENIGN` | Moderate (ML failures degrade gracefully) | **Yes** if `XGBoost` is down; **No** if `ClamAV` or `YARA` is down |
| **Profile C** | `ClamAV` (or `YARA`) | Remaining approved engines | Minimal deterministic baseline (e.g., signatures only) | Highest availability (`BENIGN` possible even if YARA & ML are offline), but **reduced detection coverage** (misses YARA rules when YARA is down) | Lowest | **Yes** for optional engines; **No** for the single required engine |

---

## 3. Issue #2C — Cancellation Semantics (`DEC-2C` — `PROPOSED`)
- **Recommended Design:** Transactional `cancel_scan_job()` locking `scan_jobs` (`FOR UPDATE`) → `worker_leases`:
  - Pre-scan (`SUBMITTED`..`QUEUED`): `CANCELLED`, `NOT_APPLICABLE`, `UNKNOWN`, `completed_at = clock_timestamp()`.
  - Mid-scan/Retry (`IN_PROGRESS`, `RETRY_PENDING`): `CANCELLED`, `PARTIAL`, `UNKNOWN` (or **`MALICIOUS`** if confirmed findings exist), active lease marked `RECLAIMED`, `completed_at = clock_timestamp()`.
  - Terminal (`COMPLETED`/`FAILED`/`CANCELLED`): `409 Conflict` / idempotent no-op (`completed_at` set once).
- **Remaining Risks:** SQL lease revocation does not kill an active OS scanner process (requires cooperative worker cancellation polling); staging cleanup must wait until lease revocation + handle release and never delete `MALICIOUS` files.

---

## 4. Issue #2D — Pre-`BENIGN` File-Integrity Verification (`DEC-2D` — `PROPOSED`)
- **Recommended Design:** Read-only immutable staging (`0444`/ACL) + single-open trusted Wryaith wrapper streaming simultaneous SHA-256 + `zINSTREAM`/buffer + SQL check that every `REQUIRED` stage has `provenance.input_hash == scan_jobs.file_hash` **and** `outcome = 'SUCCESS'` (with `AlertExceedsMax yes` for ClamAV).
- **Remaining Risks:** Does not defend against a compromised host/worker process; pre-staging Windows endpoint live-file scanning retains `FILE_SHARE_WRITE` TOCTOU unless VSS or exclusive read-sharing is used.

