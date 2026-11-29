# Wryaith — Updated Architecture Change-Impact Map (Stage 7D)

**Date:** 29 November 2026  
**Note:** `Final Output/architecture.md` has **NOT** been modified. This map reflects Stage 6 + Stage 7A (`DEC-XGB` `APPROVED`) + Stage 7C/7D (`GAP-7C-01` through `GAP-7C-06`) ready to apply **after** user approval.

| `architecture.md` Section | Existing Behavior | Target Behavior After Approval | Decision / Gap ID |
|---|---|---|---|
| **§4, §6.2, §10.3** (XGBoost) | Listed as baseline (`APPROVED`), training/eval pipeline not detailed | Record `APPROVED` XGBoost training, eval pipeline & V1 integration; add dataset provenance, zero-overlap split, `feature_schema_version`, `model_versions` activation/rollback, P/R/FPR/FNR metrics (`NEEDS DECISION` thresholds), and `OPTIONAL` ≠ `DISABLED` rule | `DEC-XGB`, `GAP-7C-01` |
| **§7.1, §7.3** (Windows Agent) | `LocalService` vs USN flagged `NEEDS CLARIFICATION` | Document `LocalService` + `ReadDirectoryChangesW` (local fixed volumes, folder ACLs, startup/`lpBytesReturned==0` reconciliation, `CancelIoEx` + `GetOverlappedResult` + `CloseHandle` shutdown) | `DEC-WIN`, `GAP-7C-06` |
| **§10.1, §10.2** (ClamAV & YARA) | `>= 100M` note; `yara-python` memory/handle not detailed | ClamAV `105M`/`AlertExceedsMax yes`/provisional `MaxScanSize`; `yara-python` tiered `data=` vs read-only `filepath=` strategy | `DEC-CLAM`, `GAP-7C-05` |
| **§12.1–12.3** (Lifecycle & Issue #2) | 4 Issue #2 items `DEFERRED`; `v_required_stages := 1` | Add `scan_attempts`, snapshotted `stage_policy` (user's Profile A/B/C), `cancel_scan_job()` (incl. `upload_sessions`), and trusted-wrapper + SQL SHA-256 gate | `DEC-2A..2D`, `GAP-7C-01..04` |
| **§13.1–13.3** (Schema & Migrations) | 8 RLS tables; no `scan_attempts` or `model_versions` | Add `scan_attempts` (with RLS), `attempt_id` + fresh `evidence_id` rule, `stage_policy` on `scan_jobs`, `model_versions`, extended `scanner_stage_results.status` | `DEC-2A`, `DEC-2B`, `DEC-XGB`, `DEC-PGSQL` |
| **§14.3–14.4** (PL/pgSQL) | Single-stage `commit_job_results()` | `record_stage_result()` + `finalize_job_attempt()` (or batched), `recover_expired_leases()` closing `ABANDONED` attempts, `cancel_scan_job()`, 3-table lock order, `NEW-01..06` fixes | `DEC-GAP01`, `GAP-7C-02..04` |
| **§16, §18** (Tests & Deferred) | Old test list & deferred items | `PG-01..11` (`NOT EXECUTED`), move approved items out of §18, keep `DEC-P013` & `DEC-XGB-THRESH` explicit | `DEC-PGSQL`, `DEC-P013` |

