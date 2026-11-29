# Wryaith — Windows `LocalService` vs. USN Journal Privilege Resolution

**Date:** 29 November 2026  
**Status:** **PROPOSED** (Recommendation only — NOT APPROVED, NOT IMPLEMENTED)  
**Related Issues:** `NEW-11`, `P-024`, `C-04`  
**References:** [architecture.md](file:///D:/Wryaith%20New/Final%20Output/architecture.md) §7.1; [Previous architecture files.md](file:///D:/Wryaith%20New/Previous%20Architecture/Previous%20architecture%20files.md) §16; [Wryaith_Problem_Register_FINAL.md](file:///D:/Wryaith%20New/Problem%20Register/Wryaith_Problem_Register_FINAL.md) P-024

---

## 1. Technical & Permission Analysis

- **USN Journal APIs:** `DeviceIoControl` with `FSCTL_QUERY_USN_JOURNAL`, `FSCTL_READ_USN_JOURNAL`, `FSCTL_ENUM_USN_DATA` on a volume handle (`\\.\C:`) opened via `CreateFileW`.
- **Required Windows Privileges:** Per Microsoft Windows SDK documentation (also noted in `Previous architecture files.md` §16, line 3844), opening a raw volume handle and querying/reading the NTFS Change Journal requires **Administrator** privileges (or `SeManageVolumePrivilege` / volume-level administrative DACL).
- **`LocalService` Capability:** `NT AUTHORITY\LocalService` is a low-privilege built-in service account. It has **neither** Administrator group membership **nor** `SeManageVolumePrivilege`, so `CreateFileW(L"\\\\.\\C:", ...)` for USN Journal operations fails with `ERROR_ACCESS_DENIED (5)`.
- **Is USN Journal Essential for V1?**
  - PRD §13.2 requires collecting supported file events for watched directories without indiscriminately uploading every file.
  - `Previous architecture files.md` §16 describes USN Journal as an optimization to track file modifications without full filesystem scans, but **does not** prove `LocalService` can use it.
  - Windows provides `ReadDirectoryChangesW` (overlapped/async I/O) which works under **`LocalService`** on any directory where `LocalService` has standard `FILE_LIST_DIRECTORY` read ACLs (user-selected watched folders, Downloads, Temp, etc.) without raw volume access or admin privileges.

---

## 2. Options Comparison

| Option | Description | Least Privilege | Attack Surface | Operational Complexity | Windows Compatibility | Maintenance | Security Implications |
|---|---|---|---|---|---|---|---|
| **A (Recommended)** | **Keep `LocalService`; defer USN Journal; use `ReadDirectoryChangesW` for watched directories in V1** | **Highest** (no admin, no `SeManageVolumePrivilege`) | **Lowest** (cannot read raw NTFS volume or bypass file ACLs) | **Low** (single service, standard Win32 API) | High (works on NTFS, ReFS, FAT32, network-mapped if permitted) | Low | Safely enforces ACLs; compromised service cannot read arbitrary protected OS/user files unless explicitly granted. |
| **B** | Keep `LocalService` + grant `SeManageVolumePrivilege` | Medium-Low (still requires volume-level privilege) | Medium (volume-level handle capabilities) | Medium (installer/SCM must configure privilege; raw volume open still often blocked by volume DACL to `Administrators`/`SYSTEM` only) | Fragile (Windows default volume DACL restricts `\\.\C:` to `Administrators` and `SYSTEM`, not `SeManageVolumePrivilege` alone) | Medium | Often fails without `SYSTEM` or `Administrators` membership anyway. |
| **C** | Separate narrowly privileged helper service for USN Journal only | Medium (isolates privilege to small reader) | Medium (adds second service + extra IPC boundary) | **High** (2 services, 2 installers, extra named-pipe ACLs) | High | High | Over-engineered for V1 modular monolith. |
| **D** | Run main agent as `LocalSystem` | **Lowest** (full local machine control) | **Highest** (any bug/RCE in Python/asyncio agent = full SYSTEM compromise) | Low | High | Low | **Unacceptable** without strict necessity; violates P-024 least-privilege rule. |

---

## 3. Recommended V1 Approach (**PROPOSED**)

- **Adopt Option A:** Keep the Windows Background Agent running as **`LocalService`** (preserving `P-024` and CNG machine-protected key isolation), **defer USN Journal integration** to a future phase (or optional enterprise/elevated collector), and use **`ReadDirectoryChangesW`** for V1 watched-directory monitoring.
- **Why:**
  1. Preserves `LocalService` least-privilege boundary without `LocalSystem` or a second helper service.
  2. Avoids `ERROR_ACCESS_DENIED` failures on raw volume handles (`\\.\C:`) under `LocalService`.
  3. Satisfies PRD §13.2 watched-directory file monitoring for V1.
- **Required Validation (`NOT EXECUTED`):**
  1. Verify `LocalService` can read `ReadDirectoryChangesW` events on configured watched directories (and document explicit ACL grant if monitoring a specific user profile folder).
  2. Verify `LocalService` can create/access its CNG machine-protected key and host `\\.\pipe\wryaith_agent` with the required DACL.
  3. Confirm PyInstaller-packaged service startup under `LocalService` on Windows 11.

