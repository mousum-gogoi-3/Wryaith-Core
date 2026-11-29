# Wryaith — File Integrity & Trust Boundary Review (Issue #2D)

**Date:** 29 November 2026  
**Status:** **PROPOSED** (Recommendation only — NOT APPROVED, NOT IMPLEMENTED)  
**References:** `Previous architecture files.md` §6, §14; `Final Output/Stage 4 Independent Review/issue_2_independent_review.md` §5

---

## 1. Threat Model & Trust Boundaries

- **Untrusted:** User-submitted files, client-supplied filenames/paths, external scanner diagnostics (`raw_engine_output`), and any pre-staging endpoint file where `FILE_SHARE_WRITE` is held by other processes.
- **Trusted (within host OS TCB):** Wryaith Ingestion Service (computes upload SHA-256) and Wryaith Worker Wrapper (opens staged handle, hashes bytes, streams to scanners, records `provenance.input_hash`), plus PostgreSQL 16 (`scan_jobs.file_hash`, `commit_job_results()`).
- **Critical Distinction:** A trusted wrapper computing `wrapper_hash` while streaming bytes proves **transmission** of those exact bytes, **not** that the scanner processed them completely. Integrity before `BENIGN` **requires BOTH**:
  1. `wrapper_hash == scan_jobs.file_hash` and `bytes_read == scan_jobs.file_size`, **AND**
  2. Valid, complete scanner protocol response (`outcome = 'SUCCESS'` with no truncation, timeout, or limit-exceeded alert).

---

## 2. 16-Point Technical Verification

1. **File identity vs. path:** Paths are mutable pointers; content identity requires SHA-256 (`file_hash`), paired on Windows with `FILE_ID_INFO` for volume-level handle tracking.
2. **Windows file handles & sharing flags:** Opening with `FILE_SHARE_READ` only (excluding `WRITE`/`DELETE`) prevents concurrent modification on Windows, whereas `FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE` allows in-place modification (**TOCTOU caveat**).
3. **Reparse points & symlinks:** `FILE_FLAG_OPEN_REPARSE_POINT` applies only to the final path component; always verify `GetFinalPathNameByHandle` containment inside the staging root.
4. **Staging permissions & immutability:** Write to server-generated UUID path; once ingestion SHA-256 matches `expected_file_hash`, mark file read-only (`0444` / Windows read-only ACL) before queuing.
5. **Hashing before/during/after:** Wrapper opens the staged file **once**, streams chunks **simultaneously** to `hashlib.sha256()` and to ClamAV `zINSTREAM` / YARA / XGBoost feature extractor, and verifies `wrapper_hash == scan_jobs.file_hash` after the stream finishes.
6. **ClamAV `zINSTREAM` completeness:** `clamd` can abort mid-stream (`INSTREAM size limit exceeded`) or hit `MaxScanSize`/`MaxRecursion` on archives; only `<id>: OK` with `AlertExceedsMax yes` proves full inspection within configured limits.
7. **Multiple scanners:** All `REQUIRED` scanners read from the same single-open wrapper buffer/stream or read-only staged file, each recording `provenance.input_hash`.
8. **Compromised host:** If the Wryaith host/root/SYSTEM is compromised, software-level hashing cannot prevent tampering (**Residual Risk**).

---

## 3. Conditions Required Before `BENIGN` (**PROPOSED**)

1. All `REQUIRED` stages in `scan_jobs.stage_policy` have `status = 'COMPLETED'` and `outcome = 'SUCCESS'` for current `attempt_id`.
2. Every `REQUIRED` stage's `provenance.input_hash` equals `scan_jobs.file_hash` (and `staging_files.file_hash`).
3. Zero confirmed malicious findings exist across all attempts for `job_id`.
4. **Tests Needed (`NOT EXECUTED`):** Simulated file swap between `ACCEPTED` and scan, truncated `zINSTREAM`, missing `input_hash`, and Windows symlink-escape test.

