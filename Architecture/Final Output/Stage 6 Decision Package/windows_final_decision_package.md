# Wryaith — Windows Monitoring & Privilege Final Decision Package (`DEC-WIN`)

**Decision ID:** `DEC-WIN`  
**Status:** **PROPOSED** (`NOT EXECUTED` on Windows 11)

---

## 1. `LocalService` Permission Model & `ReadDirectoryChangesW` Design
- **Service Account:** `NT AUTHORITY\LocalService` (no `LocalSystem`; USN Journal **DEFERRED** because raw volume handles `\\.\<drive>:` require Admin/`SYSTEM` + `SeManageVolumePrivilege`).
- **Watcher API:** `ReadDirectoryChangesW` on **local fixed NTFS/ReFS volumes only** (no network shares, no persistent removable-drive watches in V1).
- **Directory ACLs:** Onboarding/installer grants `LocalService` explicit `FILE_LIST_DIRECTORY` / `FILE_READ_DATA` ACLs on user-selected watched directories.
- **Reconciliation Strategy:**
  - **Overflow (`lpBytesReturned == 0` / `ERROR_NOTIFY_ENUM_DIR`):** Immediately re-issue async `ReadDirectoryChangesW` and trigger a directory enumeration/reconciliation scan against persisted `(path, size, mtime, file_hash)` baseline.
  - **Service Startup / Restart:** Run an incremental startup reconciliation scan on all watched directories.
- **Reparse-Point Safety:** Open reported files via `CreateFileW` + `GetFinalPathNameByHandleW` containment check inside the watched root.

## 2. What V1 Monitoring Explicitly Cannot Guarantee
- **No durable historical event log:** Transient files created and deleted while the service is stopped, restarting, or experiencing a buffer overflow (`lpBytesReturned == 0`) are **not** captured (reconciliation guarantees eventual detection of *currently present* files only).
- **No network-share or USB real-time guarantee** in V1.

