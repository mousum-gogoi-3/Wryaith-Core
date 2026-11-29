# Wryaith — Final User Approval Sheet (Plain-Language Guide)

**Date:** 29 November 2026  
**Already `APPROVED` (Stage 7A):** Training XGBoost, building its training/evaluation pipeline, and integrating XGBoost into Wryaith V1.  
**Tests Status:** All runtime tests remain **`NOT EXECUTED`**.

Please review each item below and reply with your choice (e.g., *"Approve DEC-2A, DEC-2B Profile B, DEC-GAP01 Option 2, ..."*):

| ID | Plain-Language Question | Options | Recommended Choice | Status |
|---|---|---|---|---|
| **1. `DEC-2A`** | **Keep retries isolated:** Should each scan retry get its own `attempt_id` (separate from worker locks) so an old crashed scan doesn't pollute the new retry's completeness, while still keeping any confirmed malware findings? | **Yes (Separate `attempt_id` + close abandoned attempts)** / No | **Yes** | **`PROPOSED`** |
| **2. `DEC-2B`** | **Which scanners MUST succeed to call a file `BENIGN`?** *(Note: Under Profile B, XGBoost still trains and runs on V1 scans—it just won't block `BENIGN` if the ML service hiccups.)* | **Profile A:** ClamAV + YARA + XGBoost all required<br>**Profile B:** ClamAV + YARA required; XGBoost optional (runs by default)<br>**Profile C:** Only ClamAV (or YARA) required | **Profile B** for V1 launch (promote to **Profile A** after XGBoost passes evaluation & speed tests) | **`UNDECIDED`** (Needs your choice: A, B, or C) |
| **3. `DEC-GAP01`** | **How to save multi-scanner results:** Save each scanner's findings as soon as it finishes (`record_stage_result`), then finalize the job (`finalize_job_attempt`) — OR save everything in one batch at the end? | **Option 2:** Save per-stage + finalize<br>**Option 1:** Save all at the end | **Option 2** (never loses Stage 1 malware findings if Stage 2 crashes) | **`PROPOSED`** (Needs your choice: 2 or 1) |
| **4. `DEC-2C`** | **Cancelling scans & uploads:** Should cancelling a job lock and cancel active uploads (`upload_sessions`), stop active worker locks, set `completed_at` once, and still keep any malware findings already found? | **Yes (Transactional `cancel_scan_job()`)** / No | **Yes** | **`PROPOSED`** |
| **5. `DEC-2D`** | **Checking file integrity before `BENIGN`:** Should Wryaith lock staged files read-only, hash the exact bytes read by scanners (using a small-file memory / large-file read-only strategy for YARA), and require `outcome='SUCCESS'` before saying `BENIGN`? | **Yes (Trusted-wrapper + read-only + SQL check)** / No | **Yes** | **`PROPOSED`** |
| **6. `DEC-CLAM`** | **ClamAV 100 MiB settings:** Should ClamAV be configured with `StreamMaxLength 105M`, `MaxFileSize 105M`, and `AlertExceedsMax yes` (so large/truncated archives never silently say `OK`)? | **Yes** / Shrink Wryaith limit to 50M *(not recommended)* | **Yes** | **`PROPOSED`** |
| **7. `DEC-WIN`** | **Windows background service:** Keep low-privilege `LocalService` + `ReadDirectoryChangesW` (with startup/overflow catch-up scans and clean `CancelIoEx` folder-unlock on removal) instead of high-privilege `LocalSystem`? | **Yes (`LocalService` + `ReadDirectoryChangesW`)** / No (`LocalSystem`) | **Yes** | **`PROPOSED`** |
| **8. `DEC-XGB-THRESH`** | **XGBoost dataset & accuracy targets:** Defer exact numeric precision/recall/FPR/FNR targets and dataset list until the ML evaluation step? | **Defer thresholds to ML eval** / Specify numbers now | **Defer exact numbers (`NEEDS DECISION`)** | **`NEEDS DECISION`** |
| **9. `DEC-P013`** | **PostgreSQL `search_path`:** Keep `SET search_path` deferred until we inspect extension schemas in a live PostgreSQL 16 test DB? | **Keep `DEFERRED`** | **Keep `DEFERRED`** | **`DEFERRED`** |
| **10. `DEC-PGSQL`** | **Mandatory test gate:** Require running `PG-01..11` (as `wryaith_app_user`), live ClamAV 100 MiB tests, and Windows 11 `LocalService` tests before production sign-off? | **Yes (Mandatory Gate)** | **Yes** | **`NOT EXECUTED`** |

