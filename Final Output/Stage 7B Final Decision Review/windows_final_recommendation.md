# Wryaith — Stage 7B Final Recommendation: `DEC-WIN`

- **Decision ID:** `DEC-WIN`
- **Current Status:** `PROPOSED` (`NOT EXECUTED` on Windows 11)
- **Original Problem:** `P-024` prefers `LocalService`, while USN Journal requires Admin/`SYSTEM` + `SeManageVolumePrivilege`.
- **Verified Technical Facts (Microsoft Learn — `ReadDirectoryChangesW`, `CreateFileW`):**
  - `LocalService` cannot open raw volume handles (`\\.\<drive>:`) for USN Journal (`ERROR_ACCESS_DENIED`).
  - `ReadDirectoryChangesW` works under `LocalService` on directories where `LocalService` holds `FILE_LIST_DIRECTORY` / `FILE_READ_DATA` ACLs.
  - On buffer overflow, `ReadDirectoryChangesW` returns `TRUE` with `lpBytesReturned == 0` (discarding events) or `ERROR_NOTIFY_ENUM_DIR`.
  - Network shares are unreliable (`ReadDirectoryChangesExW` rejects > 64 KB buffers on SMB).
- **Available Options:**
  - *Option A (`PROPOSED`):* Keep `LocalService`, defer USN Journal, use `ReadDirectoryChangesW` on local fixed volumes with explicit folder ACLs + startup & overflow reconciliation.
  - *Option B (`REJECTED`):* Run as `LocalSystem`.
  - *Option C:* Separate elevated USN helper service (deferred/over-engineered for V1).
- **Advantages and Disadvantages:** Option A preserves strict least privilege (`LocalService`) and CNG key isolation; trade-off is no durable cursor for transient offline/overflow files.
- **Security Implications:** Minimizes blast radius if agent is compromised; `GetFinalPathNameByHandleW` containment check blocks symlink/junction escapes.
- **Operational Implications:** Requires onboarding folder ACL setup, debounce/exclusions for high-churn directories, and bounded reconciliation scans on startup and `lpBytesReturned == 0`.
- **Dependencies:** `P-024`, Windows CNG & `\\.\pipe\wryaith_agent` ACL/SID/Authenticode checks.
- **Recommended Decision:** **Adopt Option A (`LocalService` + `ReadDirectoryChangesW` + reconciliation)**.
- **Exact Proposed Architectural Behavior:** Agent runs as `LocalService`, watches local fixed NTFS/ReFS folders with explicit read ACLs, runs startup & overflow (`lpBytesReturned == 0`) reconciliation against `(path, size, mtime, hash)` baseline, cancels overlapped I/O cleanly via `CancelIoEx` on shutdown, and explicitly documents that transient files created & deleted while offline/overflowed are not guaranteed to be captured.
- **Remaining Uncertainties:** Windows 11 `LocalService` ACL, CNG, named-pipe, and overflow tests (`NOT EXECUTED`).
- **Explicit User Approval Required:** **YES**.

