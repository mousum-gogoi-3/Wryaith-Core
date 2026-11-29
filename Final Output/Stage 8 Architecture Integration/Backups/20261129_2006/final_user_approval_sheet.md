# Wryaith — Final User Approval Sheet

**Date:** 29 November 2026  
**Already `APPROVED` (Stage 7A):** `DEC-XGB` — Training XGBoost, building its training/evaluation pipeline, and integrating XGBoost into Wryaith V1. *(This does **not** make XGBoost `REQUIRED` for scan completeness.)*  
**Validation Status:** All runtime tests remain **`NOT EXECUTED`**.

Please review each undecided item individually and state your choice (e.g., *"Approve DEC-2A, DEC-2B Profile B, DEC-GAP01 Option 2, ..."*):

| Decision ID | What It Controls | Available Choices | Recommended Choice | Current Status |
|---|---|---|---|---|
| **1. `DEC-2A`** | **Independent scan attempts:** Separate `attempt_id` from `lease_id`, never reuse `attempt_id` on retry, close abandoned attempts on lease expiry, use fresh `evidence_id` per execution, and enforce consistent lock order + `MALICIOUS` preservation. | **Approve Option A** / Reject | **Option A** | **`PROPOSED`** |
| **2. `DEC-2B`** | **V1 engine policy (`REQUIRED` vs `OPTIONAL`):** Under Profile B, `ClamAV` + `YARA` are `REQUIRED`, and `XGBoost` is `OPTIONAL` (enabled & invoked by default in V1; its failure does not block `COMPLETE`/`BENIGN`). Do not promote to Profile A automatically. | **Profile A** (all 3 `REQUIRED`)<br>**Profile B** (`ClamAV+YARA` `REQUIRED`, `XGBoost` `OPTIONAL`)<br>**Profile C** (only `ClamAV` or `YARA` `REQUIRED`) | **Profile B** for initial V1 launch | **`UNDECIDED`** *(Select Profile A, B, or C)* |
| **3. `DEC-GAP01`** | **Multi-stage result persistence:** Save each stage durably (`record_stage_result()`) before the next stage, then reconcile & release lease once (`finalize_job_attempt()`). | **Option 2** (`record_stage_result` + `finalize_job_attempt`)<br>**Option 1** (batched `commit_job_results`) | **Option 2** | **`PROPOSED`** *(Select Option 2 or 1)* |
| **4. `DEC-2C`** | **Transactional cancellation:** Lock `scan_jobs → upload_sessions → scan_attempts → worker_leases`, reject inactive uploads/chunks, never overwrite `completed_at`, require cooperative worker stop before file cleanup, and preserve `MALICIOUS`. | **Approve Option A** / Reject | **Option A** | **`PROPOSED`** |
| **5. `DEC-2D`** | **Trusted staging & YARA integrity:** Small-file in-memory `data=` hashing/scanning; large-file read-only `filepath=` with explicit residual TOCTOU caveat (configurable threshold, not fixed `16 MiB`), plus `outcome='SUCCESS'` gate. | **Approve Option A** / Reject | **Option A** | **`PROPOSED`** |
| **6. `DEC-CLAM`** | **ClamAV 100 MiB & archive limits:** `StreamMaxLength 105M`, `MaxFileSize 105M`, `AlertExceedsMax yes` (`PROPOSED`), provisional `MaxScanSize 400M` / `MaxRecursion 16` / `MaxFiles 10000` / `MaxThreads 10` / `MaxQueue 50`; `Limits.Exceeded` & errors never `BENIGN`. | **Approve Option A** / Shrink app limit to 50M *(not recommended)* | **Option A** | **`PROPOSED`** |
| **7. `DEC-WIN`** | **Windows monitoring:** Keep `LocalService` + `ReadDirectoryChangesW` (ACLs, startup/overflow reconciliation, async `CancelIoEx` completion before freeing `OVERLAPPED`/buffer, keep watch on temporary errors). | **Approve Option A** / Use `LocalSystem` *(not recommended)* | **Option A** | **`PROPOSED`** |
| **8. `DEC-XGB-THRESH`** | **ML evaluation thresholds:** Defer numeric precision/recall/FPR/FNR thresholds until held-out evaluation & ROC/PR analysis (with dataset provenance & zero-overlap split). | **Keep `DEFERRED` until ML eval** / Specify now | **Keep `DEFERRED`** | **`DEFERRED`** / **`UNDECIDED`** |
| **9. `DEC-P013`** | **PostgreSQL `search_path`:** Keep `DEFERRED` until live PostgreSQL 16 extension-schema & object-resolution inspection. | **Keep `DEFERRED`** | **Keep `DEFERRED`** | **`DEFERRED`** |
| **10. `DEC-PGSQL`** | **Pre-production validation gate:** Require `PG-01..11` (as `wryaith_app_user`), RLS checks, live ClamAV 1.5, Win11 `LocalService`, and XGBoost benchmarks before production sign-off. | **Approve Gate** | **Approve Gate** | **`NOT EXECUTED`** |
