# Wryaith — Final User Approval Sheet

**Date:** 29 November 2026  
**Approval Record:** On **29 November 2026**, the user explicitly **`APPROVED`** all eight decisions (`DEC-2A` Option A, `DEC-2B` Profile B, `DEC-GAP01` Option 2, `DEC-2C` Option A, `DEC-2D` Option A, `DEC-CLAM` Option A, `DEC-WIN` Option A, and `DEC-PGSQL` validation gate), in addition to `DEC-XGB` (`APPROVED` in Stage 7A). `DEC-XGB-THRESH` and `DEC-P013` remain **`DEFERRED`**.  
**Validation Status:** All runtime tests remain **`NOT EXECUTED`**.

| Decision ID | What It Controls | Approved / Deferred Choice | Status |
|---|---|---|---|
| **1. `DEC-2A`** | **Independent scan attempts:** Separate `attempt_id` from `lease_id`, never reuse `attempt_id` on retry, close abandoned attempts on lease expiry, use fresh `evidence_id` per execution, and enforce consistent lock order + `MALICIOUS` preservation. | **Option A** | **`APPROVED`** (29 Nov 2026) |
| **2. `DEC-2B`** | **V1 engine policy (`REQUIRED` vs `OPTIONAL`):** `ClamAV` + `YARA` are `REQUIRED`; `XGBoost` is `OPTIONAL` (enabled & invoked by default in V1; its failure does not block `COMPLETE`/`BENIGN`). Do not promote to Profile A automatically. | **Profile B** | **`APPROVED`** (29 Nov 2026) |
| **3. `DEC-GAP01`** | **Multi-stage result persistence:** Save each stage durably (`record_stage_result()`) before the next stage, then reconcile & release lease once (`finalize_job_attempt()`). | **Option 2** | **`APPROVED`** (29 Nov 2026) |
| **4. `DEC-2C`** | **Transactional cancellation:** Lock `scan_jobs → upload_sessions → scan_attempts → worker_leases`, reject inactive uploads/chunks, never overwrite `completed_at`, require cooperative worker stop before file cleanup, and preserve `MALICIOUS`. | **Option A** | **`APPROVED`** (29 Nov 2026) |
| **5. `DEC-2D`** | **Trusted staging & YARA integrity:** Small-file in-memory `data=` hashing/scanning; large-file read-only `filepath=` with explicit residual TOCTOU caveat (configurable threshold, not fixed `16 MiB`), plus `outcome='SUCCESS'` gate. | **Option A** | **`APPROVED`** (29 Nov 2026) |
| **6. `DEC-CLAM`** | **ClamAV 100 MiB & archive limits:** `StreamMaxLength 105M`, `MaxFileSize 105M`, `AlertExceedsMax yes`, provisional `MaxScanSize 400M` / `MaxRecursion 16` / `MaxFiles 10000` / `MaxThreads 10` / `MaxQueue 50`; `Limits.Exceeded` & errors never `BENIGN`. | **Option A** | **`APPROVED`** (29 Nov 2026) |
| **7. `DEC-WIN`** | **Windows monitoring:** Keep `LocalService` + `ReadDirectoryChangesW` (ACLs, startup/overflow reconciliation, async `CancelIoEx` completion before freeing `OVERLAPPED`/buffer, keep watch on temporary errors). | **Option A** | **`APPROVED`** (29 Nov 2026) |
| **8. `DEC-XGB-THRESH`** | **ML evaluation thresholds:** Defer numeric precision/recall/FPR/FNR thresholds until held-out evaluation & ROC/PR analysis (with dataset provenance & zero-overlap split). | **Keep `DEFERRED`** | **`DEFERRED`** |
| **9. `DEC-P013`** | **PostgreSQL `search_path`:** Keep `DEFERRED` until live PostgreSQL 16 extension-schema & object-resolution inspection. | **Keep `DEFERRED`** | **`DEFERRED`** |
| **10. `DEC-PGSQL`** | **Pre-production validation gate:** Require `PG-01..11` (as `wryaith_app_user`), RLS checks, live ClamAV 1.5, Win11 `LocalService`, and XGBoost benchmarks before production sign-off. | **Mandatory Validation Gate** | **`APPROVED`** / **`NOT EXECUTED`** |
