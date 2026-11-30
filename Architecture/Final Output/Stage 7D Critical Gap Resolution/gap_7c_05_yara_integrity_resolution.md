# Wryaith — `GAP-7C-05` Resolution: `yara-python` Memory & File-Handle Integrity

**Date:** 29 November 2026  
**Status:** **`PROPOSED`** (`NOT IMPLEMENTED`, `NOT EXECUTED`)  
**Official Reference:** `yara-python` Documentation (`https://yara.readthedocs.io/en/latest/yarapython.html`) — `Rules.match()` accepts `filepath=`, `data=` (in-memory `bytes`/`str`), `pid=`, `timeout=`.

---

## 1. Verified Fact: `yara-python` `Rules.match()` Is Not Chunk-Streaming
- `Rules.match(data=...)` requires the entire target byte buffer in Python RAM (**up to 100 MiB per concurrent worker** under V1's 100 MiB limit; e.g., 4 concurrent workers = up to ~400 MiB RAM just for `data` buffers).
- `Rules.match(filepath=...)` passes the path to `libyara` (`yr_rules_scan_file`) without duplicating a 100 MiB Python `bytes` object in RAM, **but** `libyara` opens the path itself.

## 2. Recommended Defensible V1 Strategy (**PROPOSED**)
1. **Small/Medium Files (configurable threshold, e.g., `<= 16 MiB`):** Read once via the trusted wrapper handle into memory, compute `hashlib.sha256()`, and pass `data=` to `rules.match(data=..., timeout=...)` (zero path reopen).
2. **Large Staged Files (`> threshold` up to `100 MiB`):** Keep staged file **immutable/read-only (`0444`/ACL)** under server-generated UUID path; verify containment via `GetFinalPathNameByHandleW` (Windows) / `O_NOFOLLOW` check; compute SHA-256 on the open handle before `rules.match(filepath=..., timeout=...)`, and re-verify file identity/hash (`staging_files.file_hash`) if modified-time/handle check indicates any risk—**or** budget `MAX_WORKERS * 100 MiB` RAM and use `data=` uniformly if host RAM permits.
3. **Explicit Limitation:** Within the trusted host TCB, read-only staging + UUID paths mitigate accidental/concurrent modification, but cannot defend against a compromised host OS/root attacker.

