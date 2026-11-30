# Wryaith — ClamAV `50M` vs. `100 MB` Configuration Resolution

**Date:** 29 November 2026  
**Status:** **PROPOSED** (Configuration recommendation — NOT APPROVED, NOT EXECUTED)  
**Related Issues:** `NEW-10`, `P-026`, `C-03`  
**References:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) §10.1, §11.1; [All knowledge and decision records.md](file:///D:/Wryaith%20New/Knowledge/All%20knowledge%20and%20decision%20records.md) §5, §6

---

## 1. Exact `50M` vs. `100 MB` Analysis

1. **Application Limit & Units (`APPROVED`):**
   - `Previous architecture files.md` §7.3 defines `MAX_FILE_SIZE = 100 * 1024 * 1024` = **104,857,600 bytes (100 MiB)**.
2. **ClamAV `StreamMaxLength` Units (`PROVISIONAL`):**
   - In `clamd.conf`, `StreamMaxLength` uses `M` as **mebibytes** (`1M = 1,048,576 bytes`). Thus `StreamMaxLength 50M` = **52,428,800 bytes (50 MiB)**.
   - `50M` is **strictly half** of Wryaith's approved 100 MiB V1 individual-file limit.
3. **Does `zINSTREAM` Chunking Bypass `StreamMaxLength`?**
   - **No.** Even though Wryaith streams in 256 KB chunks (`<4-byte length><chunk>`), the entire file is transmitted as **one logical `zINSTREAM` session** terminated by `<00 00 00 00>`. `clamd` tracks the cumulative byte count across all chunks in that stream and aborts as soon as total bytes exceed `StreamMaxLength`.

---

## 2. Current Behavior & Exact Failure Scenario

- **Scenario:** A user/SDK submits a valid 75 MiB file (`78,643,200 bytes <= 104,857,600 bytes`).
- **Result:** Wryaith accepts and stages the file (`ACCEPTED` → `QUEUED` → `IN_PROGRESS`), then streams it to `clamd` (`127.0.0.1:3310`) via `zINSTREAM`.
- **ClamAV Response:** Once cumulative bytes exceed `50M`, `clamd` terminates the stream and returns `INSTREAM size limit exceeded. ERROR` (or closes the socket).
- **Risk if Error Handling is Weak:** If the ClamAV adapter fails to distinguish `INSTREAM size limit exceeded` / `ERROR` from `OK`, or if `commit_job_results()` has `NEW-03` (hardcoded `'COMPLETED'`), Wryaith could falsely mark the stage `'COMPLETED'` and assign `verdict = 'BENIGN'` to an **unscanned** 75 MiB file!

---

## 3. Recommended Configuration (**PROPOSED — NOT EXECUTED**)

Preserve the **approved 100 MB (100 MiB) V1 application policy** and align `clamd.conf`:

| Parameter | Provisional Draft | Recommended (`PROPOSED`) | Rationale |
|---|---|---|---|
| `StreamMaxLength` | `50M` | `105M` (or `>= 100M`) | Supports full `100 * 1024 * 1024` byte files plus minor framing/overhead margin without false rejections. |
| `MaxScanSize` | Default (varies) | `>= 150M` (configurable) | Prevents `clamd` from silently truncating archive/container inspection inside a 100 MiB file before `StreamMaxLength` is hit. |
| `MaxFileSize` (clamd) | Default (varies) | `>= 100M` (configurable) | Ensures individual files extracted/scanned up to 100 MiB are not skipped as oversized. |
| `MaxThreads` | `10` | `10` (provisional) | Must be benchmarked against `MAX_WORKERS` and host RAM. |
| `MaxQueue` | `50` | `50` (provisional) | Must exceed expected concurrent `zINSTREAM` submissions. |
| `TCPSocket` / `TCPAddr` | `127.0.0.1:3310` | `127.0.0.1:3310` | Localhost-only binding; never exposed externally. |

*Note:* Changing `StreamMaxLength` alone does **not** solve all large-file issues: `MaxScanSize`, `MaxFileSize`, `RESPONSE_TIMEOUT`, container RAM, and `MaxThreads` must also be tuned and benchmarked together.

---

## 4. Required Error Handling & Completeness Behavior

- **Adapter Parsing:** Any `clamd` response not strictly matching `<stream>: OK\0` or `<stream>: <sig> FOUND\0` (including `ERROR`, `INSTREAM size limit exceeded`, connection reset, truncated/oversized > 1 MB response, or `>= RESPONSE_TIMEOUT`) **must** emit Structure A `outcome = 'ERROR'` (or `'TIMEOUT'`), `findings = []`, and diagnostic text in `raw_engine_output` (≤ 10 KB).
- **Never Partial-Clean:** A truncated or rejected stream **must never** emit `outcome = 'SUCCESS'` or produce `verdict = 'BENIGN'`.
- **Completeness:** Under `commit_job_results()` (`NEW-03` fix), `ERROR`/`TIMEOUT` persists as `scanner_stage_results.status = 'FAILED'`, yielding `completeness = 'PARTIAL'` and `lifecycle_state = 'FAILED'` (preserving `verdict = 'MALICIOUS'` if another stage confirmed malware, otherwise `verdict = 'UNKNOWN'`).

---

## 5. Memory, Bandwidth, Timeout & Queue Implications

- **Client/Backend Memory:** O(256 KB) per stream (streaming chunks).
- **ClamAV Daemon Memory & Disk:** `clamd` buffers incoming `zINSTREAM` data to its temporary directory (`TemporaryDirectory`) and loads signature databases in RAM; increasing `StreamMaxLength` to `105M` with `MaxThreads = 10` means up to ~1 GiB of concurrent temp disk/stream I/O under peak load.
- **Timeouts:** A 100 MiB stream over loopback + signature/archive inspection takes significantly longer than a 1 MB file; `RESPONSE_TIMEOUT` must be sized for 100 MiB worst-case scan time (and `worker_leases.lease_duration` / heartbeat must exceed `RESPONSE_TIMEOUT`).

---

## 6. Required Validation Test Cases (`NOT EXECUTED`)

1. **Boundary 100 MiB Clean File:** Stream exactly `104,857,600` bytes; verify `clamd` returns `OK` (not `INSTREAM size limit exceeded`).
2. **Oversized >100 MiB Rejection:** Verify Wryaith API rejects > `104,857,600` bytes before ClamAV; also test `clamd` directly with `106M` to confirm `ERROR` is mapped to `FAILED`/`PARTIAL`/`UNKNOWN` (never `BENIGN`).
3. **EICAR at Tail of 99 MiB File:** Verify `FOUND` is returned (proving full stream was scanned, not truncated at 50 MiB).
4. **Timeout / Socket Drop / >1 MB Response:** Verify strict `>=` deadline closes socket without draining and records `TIMEOUT`/`ERROR`.
5. **Concurrent 100 MiB Streams:** Test `MaxThreads` / `MaxQueue` saturation behavior.

