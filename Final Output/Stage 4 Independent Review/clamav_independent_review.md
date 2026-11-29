# Wryaith — Stage 4 Independent Review of ClamAV Configuration

**Date:** 29 November 2026  
**Status:** **PROPOSED** (Independent Review — NOT APPROVED, NOT EXECUTED)  
**Reviewed Document:** [clamav_configuration_resolution.md](file:///D:/Wryaith%20New/Final%20Output/Stage%203%20Decision%20Resolution/clamav_configuration_resolution.md)  
**Technical Sources Cited:**
- ClamAV Official `clamd` Protocol Documentation: `https://docs.clamav.net/manual/Usage/ClamdProtocol.html`
- ClamAV Official `clamd.conf` / Configuration Reference (`StreamMaxLength`, `MaxScanSize`, `MaxFileSize`, `AlertExceedsMax`): `https://docs.clamav.net/manual/Usage/Configuration.html`

---

## 1. Verified Semantics & Unit Analysis (Facts vs. Recommendations)

- **Verified Facts (Official ClamAV Docs):**
  1. **Units:** `clamd.conf` size suffixes (`M`) are binary mebibytes (`1M = 1,048,576` bytes). Wryaith's `100 MB` V1 limit (`MAX_FILE_SIZE = 100 * 1024 * 1024`) is `104,857,600` bytes (`100 MiB`).
  2. **`zINSTREAM` Framing:** `zINSTREAM\0` followed by `<4-byte big-endian length><chunk>` chunks, terminated by `<00 00 00 00>`. Multiple chunks form **one continuous logical stream**.
  3. **`StreamMaxLength`:** Applies to the **total cumulative stream size**. `50M` (`52,428,800` bytes) aborts any stream > 50 MiB with `INSTREAM size limit exceeded`. 256 KB chunking does **not** reset this limit.
  4. **`MaxFileSize`:** Skips any single file (or nested archive member) larger than this threshold.
  5. **`MaxScanSize`:** Caps total bytes scanned per input **including** recursive archive decompression (archive size + sum of uncompressed members). A 100 MiB compressed archive can easily expand beyond `150M` internally!
  6. **`AlertExceedsMax` (CRITICAL SECURITY FINDING):**
     - When `AlertExceedsMax no` (default), if an archive hits `MaxScanSize` or `MaxRecursion`, ClamAV stops scanning remaining members and can return **`OK`** if nothing matched in the scanned prefix—**a silent partial scan!**
     - When `AlertExceedsMax yes`, exceeding `MaxFileSize`, `MaxScanSize`, or `MaxRecursion` returns **`Heuristics.Limits.Exceeded FOUND`**.

---

## 2. Assessment of Stage 3 Values & Required Safeguards

| Parameter | Stage 3 Proposal | Stage 4 Conclusion | Recommended Value (`PROPOSED`) |
|---|---|---|---|
| `StreamMaxLength` | `>= 105M` | **SUFFICIENT** (covers 100 MiB + margin) | `105M` |
| `MaxFileSize` | `>= 100M` | **REVISED** (match `StreamMaxLength` to avoid exact-boundary skip) | `105M` |
| `MaxScanSize` | `>= 150M` | **CONDITIONALLY SUFFICIENT** (must pair with `AlertExceedsMax yes` + recursion/file limits) | `250M` (or `150M`–`250M` configurable, benchmarked against RAM/disk) |
| `AlertExceedsMax` | *Omitted in Stage 3* | **CRITICAL MISSING SAFEGUARD** | `yes` — **and** adapter must treat `Heuristics.Limits.Exceeded` as **`ERROR` / `PARTIAL` (never `BENIGN` and never auto-`MALICIOUS` without policy)** |
| `MaxRecursion` / `MaxFiles` | *Omitted in Stage 3* | **REQUIRED BOMB SAFEGUARD** | Explicitly bounded (e.g., `MaxRecursion 16`, `MaxFiles 10000` — provisional, benchmarked) |
| `MaxThreads` / `MaxQueue` | `10` / `50` | **PROVISIONAL** (requires load test) | `10` / `50` (configurable) |

---

## 3. Security Invariant: Distinguishing Clean from Incomplete

A rejected, truncated, timed-out, limit-exceeded, or crashed ClamAV scan **must never** return `outcome = 'SUCCESS'` with `findings = []`:
- `stream: OK` (and `AlertExceedsMax yes` active) → `outcome = 'SUCCESS'`, `findings = []`.
- `stream: Heuristics.Limits.Exceeded FOUND` → `outcome = 'ERROR'` (limit exceeded / incomplete scan), `findings = []`, `raw_engine_output` preserved (≤ 10 KB).
- `stream: <other_sig> FOUND` → `outcome = 'SUCCESS'`, `findings = [Structure B]`.
- `INSTREAM size limit exceeded`, `ERROR`, socket reset/restart, > 1 MB response, malformed response, or `time.monotonic() >= deadline` → `outcome = 'ERROR'` or `'TIMEOUT'`, close socket immediately without draining.

**Status:** **PROPOSED** (`NOT EXECUTED` against live `clamd` 1.5).
