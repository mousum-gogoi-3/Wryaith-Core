# Wryaith — ClamAV Final Decision Package (`DEC-CLAM`)

**Decision ID:** `DEC-CLAM`  
**Status:** **PROPOSED** (`NOT EXECUTED` against live `clamav/clamav:1.5`)  
**Unit Distinction:** `100 MB` V1 policy (`MAX_FILE_SIZE = 100 * 1024 * 1024`) = **104,857,600 bytes (100 MiB)**. `clamd.conf` `M` suffix = binary MiB (`1,048,576` bytes).

---

## 1. Verified Semantics vs. Benchmark-Dependent Values

| Setting | Classification | Value (`PROPOSED`) | Rationale & Caveat |
|---|---|---|---|
| `StreamMaxLength` | **Verified Semantics** | **`105M`** | Prior `50M` rejects 51–100 MiB files (`INSTREAM size limit exceeded`). `105M` covers `100 MiB` + margin. 256 KB chunking does **not** reset `StreamMaxLength`. |
| `MaxFileSize` | **Verified Semantics** | **`105M`** | Matches `StreamMaxLength` so `100 MiB` files are not skipped at exact boundary. |
| `AlertExceedsMax` | **Verified Semantics** | **`yes`** | **Mandatory:** With `no` (default), archives hitting `MaxScanSize`/`MaxRecursion` can silently return **`OK`**. With `yes`, ClamAV returns `Heuristics.Limits.Exceeded FOUND`. |
| `MaxScanSize` | **Benchmark-Dependent (Provisional)** | **`400M`** (upstream default) or **`250M`** (provisional) | **Do NOT treat `250M` as a verified final production value**; it is lower than ClamAV's `400M` default and must be benchmarked on target RAM/disk with 100 MiB archives. |
| `MaxRecursion` / `MaxFiles` | **Benchmark-Dependent (Provisional)** | **`16`** / **`10000`** (upstream defaults) | Provisional DoS bounds; require live zip-bomb testing. |
| `MaxThreads` / `MaxQueue` | **Benchmark-Dependent (Provisional)** | **`10`** / **`50`** | Provisional concurrency limits. |

## 2. Conditions That Must Never Yield `BENIGN`
`INSTREAM size limit exceeded`, `Heuristics.Limits.Exceeded FOUND`, `ERROR`, `TIMEOUT` (`time.monotonic() >= deadline`), socket reset/daemon restart, > 1 MB or malformed response → **must** map to `outcome = 'ERROR'`/`'TIMEOUT'` → `scanner_stage_results.status = 'FAILED'` → `completeness = 'PARTIAL'` (never `BENIGN`).

