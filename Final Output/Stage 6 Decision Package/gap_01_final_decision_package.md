# Wryaith — GAP-01 Final Decision Package

**Decision ID:** `DEC-GAP01`  
**Status:** **PROPOSED** (Awaiting Explicit User Selection — Do Not Implement Yet)  
**Problem:** `commit_job_results()` currently accepts one `p_scanner_engine`, immediately checks `v_completed_stages < v_required_stages`, finalizes `scan_jobs` (`FAILED`/`PARTIAL` if `< v_required_stages`), and releases `worker_leases` (`'RELEASED'`). Whenever `v_required_stages > 1`, Stage 1 prematurely terminates the job and releases the lease, blocking Stage 2.

---

## Option Comparison

| Criterion | Option 1: Single Multi-Stage `commit_job_results()` | Option 2: `record_stage_result()` + `finalize_job_attempt()` (**PREFERRED**) |
|---|---|---|
| **Immediate persistence of `MALICIOUS` findings** | **No** — Stage 1 findings sit in worker memory until all stages finish; lost if worker crashes during Stage 2. | **Yes** — Stage 1 `MALICIOUS` findings are durably committed immediately before Stage 2 starts. |
| **Atomicity** | Single transaction commits all stages, findings, job outcome, and lease release. | Each stage commit is atomic; `finalize_job_attempt()` atomically computes completeness/verdict and releases lease. |
| **Lease ownership & stale workers** | Lease remains `ACTIVE` until single commit; `lease_version` + `worker_id` fencing enforced once. | Lease remains `ACTIVE` across all `record_stage_result()` calls and is released (`ROW_COUNT = 1`) only in `finalize_job_attempt()`. |
| **Multi-stage execution** | Requires worker to buffer all Stage A envelopes until end. | Natural fit for sequential or streaming multi-engine pipelines (`ClamAV` → `YARA` → `XGBoost`). |
| **Worker crashes & retries** | Crash mid-attempt loses Stage 1 work; retry re-runs all stages. | Crash during Stage 2 preserves Stage 1 `MALICIOUS` findings in DB (`DEC-2A` ensures `completeness` still isolates to new `attempt_id`). |
| **Duplicate submissions** | Enforced via `UNIQUE (attempt_id, scanner_engine, stage_order)`. | Enforced via `UNIQUE (attempt_id, scanner_engine, stage_order)` on `record_stage_result()`. |
| **Partial failures** | All stage outcomes evaluated together at commit. | Failed stage recorded via `record_stage_result(outcome='ERROR')`; `finalize_job_attempt()` still runs and sets `FAILED`/`PARTIAL` (preserving `MALICIOUS`). |
| **Transaction complexity** | **Lower** (1 SQL function). | **Slightly higher** (2 SQL functions, but clean separation of concerns). |
| **Historical result preservation** | Preserved per `attempt_id`. | Preserved per `attempt_id` (even for crashed attempts!). |

---

## Recommendation (**PROPOSED**)
- **Preferred Option:** **Option 2 (`record_stage_result()` + `finalize_job_attempt()`)** because it durably preserves `MALICIOUS` evidence as soon as any stage detects it, even if a later stage crashes the worker.
- **Simpler Alternative:** **Option 1** is also technically sound if you prefer a single SQL entry point and accept re-running Stage 1 on a Stage 2 worker crash.
- **Required User Decision:** Approve **Option 2** (recommended) or **Option 1**.

