# Wryaith — Stage 5 Completion Report

**Date:** 29 November 2026  
**Stage:** Stage 5 — Critical Finding Verification & Architectural Decision Preparation  
**Architecture Modified?:** **No** (`architecture.md` SHA-256 `8383712B46503148E0A5503DFAAC88B37408C601372FE46B8EF90E93BC70063C`, LastWriteTime `2026-11-29 18:48:07` unchanged)  
**Original & Stage 1–4 Docs Modified?:** **No**  
**Tests Executed:** **0** (`NOT EXECUTED`)

---

## Answers to All 15 Required Questions

1. **Was GAP-01 confirmed?** **Yes** — verified directly in `Previous architecture files.md` lines 1099–1489.
2. **What exact logic causes it?** `commit_job_results()` accepts a single `p_scanner_engine`, immediately checks `v_completed_stages < v_required_stages` (line 1439), transitions `scan_jobs` to `'FAILED'`/`'PARTIAL'`, and releases the `worker_leases` row (`'RELEASED'`, line 1469)—blocking any subsequent required stage from committing.
3. **What transaction model is recommended?** **Option 2 (`record_stage_result()` + `finalize_job_attempt()`, `PROPOSED`)** so Stage 1 `MALICIOUS` findings are durably persisted immediately before Stage 2 runs, with Option 1 (batched multi-stage `commit_job_results()`) as a simpler alternative.
4. **Should `attempt_id` remain independent from `lease_id`?** **Yes (`PROPOSED`)** — `scan_jobs 1:N scan_attempts 1:N worker_leases` and `scan_attempts 1:N scanner_stage_results/findings`.
5. **What V1 scanner stages are explicitly required by approved sources?** Approved detection engines in the V1 stack are `ClamAV`, `YARA`, and `XGBoost` (`LightGBM` is `DEFERRED`, `Isolation Forest` is `PROPOSED`, `Qwen3` is AI Investigator only), **but the approved sources do NOT specify which subset is `REQUIRED` vs. `OPTIONAL` in the default V1 profile.**
6. **What decisions still require user input?** (a) Default V1 `REQUIRED` vs `OPTIONAL` engine list (`#2B`); (b) GAP-01 Option 1 vs Option 2; (c) approval of `#2A`, `#2C`, `#2D`, ClamAV config, and Windows `LocalService` + `ReadDirectoryChangesW` design; (d) `search_path` investigation (`P-013`).
7. **Does the proposed integrity model prove scanner-input identity and completion?** **Only when combined (`PROPOSED`):** read-only immutable staging + single-open trusted Wryaith wrapper simultaneous SHA-256 streaming + SQL `input_hash` verification **plus** a valid complete scanner response (`outcome = 'SUCCESS'` with `AlertExceedsMax yes`), subject to explicit host-TCB and pre-staging Windows `FILE_SHARE_WRITE` TOCTOU caveats.
8. **What ClamAV settings are verified, and what remains provisional?** Verified from official ClamAV docs: `M` = binary MiB, `StreamMaxLength 105M`, `MaxFileSize 105M`, `AlertExceedsMax yes` (mandatory so truncated archives don't return `OK`). Provisional (require live benchmarking): `MaxScanSize` (`400M` upstream default vs `250M` benchmark), `MaxRecursion 16`, `MaxFiles 10000`, `MaxThreads 10`, `MaxQueue 50`.
9. **What ClamAV conditions must never result in `BENIGN`?** `INSTREAM size limit exceeded`, `Heuristics.Limits.Exceeded FOUND`, `ERROR`, `TIMEOUT`, socket reset/daemon restart, > 1 MB or malformed response.
10. **Is the Windows monitoring proposal defensible?** **Yes (`PROPOSED`)** — `LocalService` + `ReadDirectoryChangesW` on local fixed volumes with explicit folder read ACLs, startup + `lpBytesReturned == 0` (`ERROR_NOTIFY_ENUM_DIR`) reconciliation sweeps, and `GetFinalPathNameByHandle` symlink checks, while explicitly acknowledging no durable history of transient offline/overflow events.
11. **What PostgreSQL tests have been added?** `PG-01` through `PG-11` in `postgresql_corrected_test_specifications.md` covering GAP-01, `#2A`–`#2D`, `GAP-01`–`GAP-06`, all 8 RLS tables as `wryaith_app_user`, Issue #6A, and outcome invariants.
12. **Were any tests executed?** **No** (`0` executed).
13. **Were all original and previous-stage documents preserved?** **Yes.**
14. **Was `architecture.md` left unchanged?** **Yes** (verified by SHA-256 and timestamp before and after).
15. **Which decisions are mature enough for explicit user approval?** GAP-01 fix model, `#2A` independent `attempt_id`, `#2B` policy framework (once user picks V1 `REQUIRED` engines), `#2C` `cancel_scan_job()`, `#2D` trusted-wrapper + SQL integrity model, ClamAV `105M`/`AlertExceedsMax yes`, and Windows `LocalService` + `ReadDirectoryChangesW` + reconciliation.

## Files Created in `D:\Wryaith New\Final Output\Stage 5 Critical Verification\`
- [gap_01_multistage_commit_investigation.md](file:///D:/Wryaith%20New/Final%20Output/Stage%205%20Critical%20Verification/gap_01_multistage_commit_investigation.md)
- [issue_2_final_technical_recommendations.md](file:///D:/Wryaith%20New/Final%20Output/Stage%205%20Critical%20Verification/issue_2_final_technical_recommendations.md)
- [file_integrity_trust_boundary_review.md](file:///D:/Wryaith%20New/Final%20Output/Stage%205%20Critical%20Verification/file_integrity_trust_boundary_review.md)
- [clamav_verified_configuration.md](file:///D:/Wryaith%20New/Final%20Output/Stage%205%20Critical%20Verification/clamav_verified_configuration.md)
- [windows_monitoring_verified_design.md](file:///D:/Wryaith%20New/Final%20Output/Stage%205%20Critical%20Verification/windows_monitoring_verified_design.md)
- [postgresql_corrected_test_specifications.md](file:///D:/Wryaith%20New/Final%20Output/Stage%205%20Critical%20Verification/postgresql_corrected_test_specifications.md)
- [stage_5_completion_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%205%20Critical%20Verification/stage_5_completion_report.md)

