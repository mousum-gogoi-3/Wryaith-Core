# Wryaith — Windows Monitoring Verified Design (`LocalService` + `ReadDirectoryChangesW`)

**Date:** 29 November 2026  
**Status:** **PROPOSED** (`NOT EXECUTED` on Windows 11)  
**Official Sources Cited:**
- Microsoft Learn — `ReadDirectoryChangesW` / `ReadDirectoryChangesExW`: `https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-readdirectorychangesw`
- Microsoft Learn — `CreateFileW` & `GetFinalPathNameByHandleW`: `https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew`

---

## 1. Verified Windows API Semantics (`ReadDirectoryChangesW`)

- **Buffer Overflow (`lpBytesReturned == 0` / `ERROR_NOTIFY_ENUM_DIR`):** Per Microsoft Learn, when changes occur faster than the buffer can be drained, `ReadDirectoryChangesW` returns `TRUE` with **`lpBytesReturned == 0`** (discarding all accumulated events) or `ERROR_NOTIFY_ENUM_DIR`. The application **must** treat this as a resync trigger and perform a directory enumeration/reconciliation scan, then immediately re-issue the async `ReadDirectoryChangesW` request.
- **Network Shares:** Unreliable over SMB; `ReadDirectoryChangesExW` explicitly fails with `ERROR_INVALID_PARAMETER` if buffer length `> 64 KB` over network shares.
- **Offline / Restart Gaps:** `ReadDirectoryChangesW` is an in-memory live watcher with **no durable cursor**; events while the service is stopped/crashed are permanently missed.
- **Privilege Boundary:** Works under **`NT AUTHORITY\LocalService`** on local fixed volumes for any directory where `LocalService` holds `FILE_LIST_DIRECTORY` / `FILE_READ_DATA` read ACLs—**no** Administrator or `SeManageVolumePrivilege` required.

---

## 2. Defensible V1 Least-Privilege Design (**PROPOSED**)

1. **Service Identity:** `LocalService` (no `LocalSystem`; USN Journal deferred).
2. **Scope:** Local fixed NTFS/ReFS volumes only; exclude network shares and persistent removable-drive watches in V1.
3. **ACLs:** Installer/onboarding grants `LocalService` explicit read ACLs on user-selected watched directories.
4. **Reconciliation Strategy (What It Can and Cannot Guarantee):**
   - **Startup & Overflow (`lpBytesReturned == 0` / `ERROR_NOTIFY_ENUM_DIR`) Reconciliation:** Enumerates watched directories against persisted `(path, file_size, mtime, file_hash)` baseline to catch missed creates/modifications.
   - **Honest Guarantee Boundary:** Guarantees **eventual detection of currently present files** on watched local directories after restarts/overflows; does **not** guarantee a complete historical log of transient files created and deleted while offline or during an overflow.
5. **Reparse-Point Safety:** Open reported paths with `CreateFileW` + `GetFinalPathNameByHandleW` containment check inside the watched root.
6. **Shutdown & Handle Lifetime:** Cancel pending overlapped I/O (`CancelIoEx`) and close directory handles cleanly on service stop/pause.

