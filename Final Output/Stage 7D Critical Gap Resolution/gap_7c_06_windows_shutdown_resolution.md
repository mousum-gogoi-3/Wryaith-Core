# Wryaith — `GAP-7C-06` Resolution: Windows `ReadDirectoryChangesW` Handle Shutdown & Folder-Lock UX

**Date:** 29 November 2026  
**Status:** **`PROPOSED`** (`NOT IMPLEMENTED`, `NOT EXECUTED`)  
**Official Reference:** Microsoft Learn — `CancelIoEx` (`https://learn.microsoft.com/en-us/windows/win32/fileio/cancelioex-func`), `ReadDirectoryChangesW`

---

## 1. Handle Ownership & Race Analysis
- **Owner:** The `LocalService` Windows Background Agent owns every `hDirectory` handle (opened with `FILE_FLAG_OVERLAPPED | FILE_FLAG_BACKUP_SEMANTICS`), its `OVERLAPPED` struct, and its notification buffer. The PySide6 GUI **never** holds directory handles.
- **Why Premature `CloseHandle()` Fails:** Calling `CancelIoEx(hDirectory, lpOverlapped)` only *requests* cancellation and returns immediately; freeing `OVERLAPPED`/buffer or calling `CloseHandle()` before the OS completes the I/O causes undefined behavior / memory corruption.

## 2. Safe Shutdown & Folder-Removal Sequence (**PROPOSED**)
1. **Trigger:** Either service stop/restart **or** GUI sends `"remove_watched_folder"` over `\\.\pipe\wryaith_agent`.
2. **Cancel I/O:** Agent calls `CancelIoEx(hDirectory, &overlapped)` (or `NULL` to cancel all pending I/O on that handle).
3. **Wait for Completion:** Agent waits on `GetOverlappedResult(hDirectory, &overlapped, &bytes, TRUE)` (or IOCP `GetQueuedCompletionStatus`) until it returns with **`ERROR_OPERATION_ABORTED`** (confirming the kernel is done with `OVERLAPPED` and the buffer).
4. **Release Resources:** Free `OVERLAPPED`/buffer, then call `CloseHandle(hDirectory)`.
5. **External Deletion/ACL Revocation:** If a watched folder is deleted or `LocalService` ACLs are revoked externally, handle `ERROR_ACCESS_DENIED` / `ERROR_INVALID_HANDLE` cleanly, run steps 2–4, mark the watch `INACTIVE`, and alert the GUI without elevating privileges.

