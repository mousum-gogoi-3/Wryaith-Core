# Wryaith — ClamAV Verified Configuration & Outcome Mapping

**Date:** 29 November 2026  
**Status:** **PROPOSED** (`NOT EXECUTED` against live `clamav/clamav:1.5`)  
**Official Sources Cited:**
- ClamAV Official Documentation — `ClamdProtocol`: `https://docs.clamav.net/manual/Usage/ClamdProtocol.html`
- ClamAV Official Configuration Reference (`clamd.conf` / `clamd.conf.sample`): `https://docs.clamav.net/manual/Usage/Configuration.html`

---

## 1. Verified `clamd.conf` Parameter Semantics

*(Note: `M` in `clamd.conf` = binary mebibytes `1,048,576` bytes. Wryaith V1 limit `100 MB` = `100 * 1024 * 1024` = `104,857,600` bytes = `100 MiB`.)*

| Setting | Verified Semantics | Official Default | Risk / Caveat | Recommendation (`PROPOSED`) | Source |
|---|---|---|---|---|---|
| `StreamMaxLength` | Max cumulative bytes accepted in one `INSTREAM` session (`256 KB` chunking does **not** reset it) | `100M` (prior draft had `50M`) | `50M` rejects valid 51–100 MiB files | **`105M`** (supports 100 MiB + margin) | `ClamdProtocol.html` / `Configuration.html` |
| `MaxFileSize` | Max individual file (or extracted archive member) scanned; larger files skipped | `100M` | Exact `100M` risks boundary skip | **`105M`** (matches `StreamMaxLength`) | `Configuration.html` |
| `MaxScanSize` | Max cumulative bytes scanned per input including archive decompression | **`400M`** | Stage 4's `250M` is **lower** than upstream `400M` default; 100 MiB zip can expand >250 MiB | **`400M`** (upstream default) or **`250M`** only as provisional benchmark | `Configuration.html` |
| `MaxRecursion` | Max nested archive depth | `16` (or `17` minor-dep) | Unbounded recursion enables zip-bomb DoS | **`16`** (provisional, benchmarked) | `Configuration.html` |
| `MaxFiles` | Max files scanned inside an archive/container | `10000` | Unbounded count enables inode/CPU exhaustion | **`10000`** (provisional, benchmarked) | `Configuration.html` |
| `AlertExceedsMax` | If `yes`, hitting `MaxFileSize`/`MaxScanSize`/`MaxRecursion` emits `Heuristics.Limits.Exceeded FOUND` | **`no`** | With `no` (default), truncated archives can silently return **`OK`**! | **`yes`** (mandatory safeguard) | `Configuration.html` |

---

## 2. Explicit ClamAV-to-Wryaith Outcome Mapping (**PROPOSED**)

**Mandatory Invariant:** Stream rejection, truncation, archive-limit hit, timeout, or protocol error **must never** map to `BENIGN`.

| ClamAV Condition / Response | Adapter `outcome` | `scanner_stage_results.status` | `lifecycle_state` (if no malware) | `completeness` | `verdict` (if no other malware) |
|---|---|---|---|---|---|
| `<stream>: OK\0` (with `AlertExceedsMax yes`) | `SUCCESS` | `COMPLETED` | `COMPLETED` (if all req. done) | `COMPLETE` | `BENIGN` (if integrity verified) |
| `<stream>: <sig> FOUND\0` (excluding `Limits.Exceeded`) | `SUCCESS` | `COMPLETED` | `COMPLETED` (if all req. done) | `COMPLETE` | **`MALICIOUS`** (per policy) |
| `Heuristics.Limits.Exceeded FOUND` (archive/file limit hit) | `ERROR` | `FAILED` | `FAILED` | `PARTIAL` | `UNKNOWN` (or `SUSPICIOUS` per future policy) |
| `INSTREAM size limit exceeded. ERROR` | `ERROR` | `FAILED` | `FAILED` | `PARTIAL` | `UNKNOWN` |
| Socket error / daemon restart / >1 MB or malformed response | `ERROR` | `FAILED` | `FAILED` | `PARTIAL` | `UNKNOWN` |
| `time.monotonic() >= deadline` | `TIMEOUT` | `FAILED` | `FAILED` | `PARTIAL` | `UNKNOWN` |

*(If another stage confirmed `MALICIOUS`, `verdict` remains **`MALICIOUS`** even when ClamAV is `FAILED`/`PARTIAL`.)*

