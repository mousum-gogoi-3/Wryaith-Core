# Wryaith — Stage 7B Final Recommendation: `DEC-CLAM`

- **Decision ID:** `DEC-CLAM`
- **Current Status:** `PROPOSED` (`NOT EXECUTED` against live `clamav/clamav:1.5`)
- **Original Problem:** Provisional `StreamMaxLength 50M` rejects valid 51–100 MiB files under Wryaith's `100 MB` (`100 MiB`) V1 policy, and `AlertExceedsMax no` can silently return `OK` on truncated archives.
- **Verified Technical Facts (Official ClamAV Docs — `docs.clamav.net/manual/Usage/Configuration.html`, `ClamdProtocol.html`):**
  - `M` = binary MiB (`1,048,576` bytes); Wryaith `100 MB` = `104,857,600` bytes (`100 MiB`).
  - `StreamMaxLength` applies to cumulative `zINSTREAM` payload (256 KB chunking does **not** reset it).
  - Upstream `clamd.conf.sample` defaults: `StreamMaxLength 100M`, `MaxFileSize 100M`, `MaxScanSize 400M`, `MaxRecursion 16`, `MaxFiles 10000`, `AlertExceedsMax no`.
  - With `AlertExceedsMax yes`, limit hits emit `Heuristics.Limits.Exceeded FOUND`.
- **Available Options:**
  - *Option A (`PROPOSED`):* `StreamMaxLength 105M`, `MaxFileSize 105M`, `AlertExceedsMax yes`, provisional `MaxScanSize 400M` (or `250M` benchmarked), `MaxRecursion 16`, `MaxFiles 10000`, `MaxThreads 10`, `MaxQueue 50`.
  - *Option B (`REJECTED`):* Lower Wryaith V1 policy to 50 MiB (violates approved 100 MiB requirement).
- **Advantages and Disadvantages:** Option A preserves 100 MiB V1 policy and eliminates silent archive truncation; requires RAM/disk benchmarking for `MaxScanSize`/`MaxThreads`.
- **Security Implications:** Ensures truncated, oversized, timed-out, or limit-exceeded scans **never** return `BENIGN` (`Heuristics.Limits.Exceeded` → `ERROR`/`FAILED`/`PARTIAL`).
- **Operational Implications:** 10 concurrent 105 MiB streams require ~1 GiB temp disk/I/O headroom; `RESPONSE_TIMEOUT` must exceed 100 MiB scan time.
- **Dependencies:** `NEW-03` (`outcome` → `FAILED` mapping), `DEC-2D`.
- **Recommended Decision:** **Adopt Option A** (separating verified `105M`/`AlertExceedsMax yes` from provisional benchmark-dependent `MaxScanSize`/`MaxThreads`/`MaxQueue`).
- **Exact Proposed Architectural Behavior:** `clamd.conf` configured per Option A; adapter maps `OK` → `SUCCESS`/`[]`, `<sig> FOUND` → `SUCCESS`/[Structure B], `Heuristics.Limits.Exceeded FOUND` / `INSTREAM size limit exceeded` / socket error / >1 MB response / `>= deadline` → `ERROR` or `TIMEOUT` → `FAILED`/`PARTIAL`.
- **Remaining Uncertainties:** Live `clamav/clamav:1.5` benchmarks (`NOT EXECUTED`).
- **Explicit User Approval Required:** **YES**.

