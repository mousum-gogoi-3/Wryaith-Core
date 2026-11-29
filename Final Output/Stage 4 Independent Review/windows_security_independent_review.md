# Wryaith — Stage 4 Independent Review of Windows Security & Monitoring

**Date:** 29 November 2026  
**Status:** **PROPOSED** (Independent Review — NOT APPROVED, NOT IMPLEMENTED)  
**Reviewed Document:** [windows_privilege_resolution.md](file:///D:/Wryaith%20New/Final%20Output/Stage%203%20Decision%20Resolution/windows_privilege_resolution.md)

---

## 1. Privilege & USN Journal Assessment

- **USN Journal (`FSCTL_QUERY_USN_JOURNAL` / `FSCTL_READ_USN_JOURNAL`):** Confirmed to require Administrator / `SYSTEM` volume DACL and `SeManageVolumePrivilege` on `\\.\<drive>:`. `LocalService` cannot open raw volume handles.
- **V1 Necessity:** No V1 requirement mandates raw NTFS volume journal access; PRD §13.2 requires authorized monitoring of supported file events on watched locations.
- **Conclusion:** Running as **`LocalService`** with **`ReadDirectoryChangesW`** (deferring USN Journal) is **defensible and recommended (`PROPOSED`)** for V1 least privilege, **provided** all limitations and reconciliation mechanisms below are enforced.

---

## 2. Comprehensive `ReadDirectoryChangesW` Evaluation & Limitations

| Factor | Technical Behavior under `LocalService` | V1 Mitigation / Policy (**PROPOSED**) |
|---|---|---|
| **Directory/File ACLs** | `LocalService` lacks default read access to arbitrary `C:\Users\<user>\` profiles. | Onboarding/installer grants `LocalService` explicit `FILE_LIST_DIRECTORY` / `FILE_READ_DATA` ACLs on user-selected watched directories only. |
| **Recursive Monitoring** | `bWatchSubtree = TRUE` monitors subdirectories on local NTFS/ReFS volumes. | Supported; bounded per-watcher handle count for multiple watched roots. |
| **Buffer Overflow & High Volume** | Burst activity overflows the `ReadDirectoryChangesW` buffer, returning `ERROR_NOTIFY_ENUM_DIR` and **silently dropping filenames**. | Allocate appropriately sized async buffers per watched root; on `ERROR_NOTIFY_ENUM_DIR`, trigger a **bounded directory reconciliation scan** (mtime/size/hash). |
| **Service Crashes / Restarts / Offline** | `ReadDirectoryChangesW` has **no durable cursor**; changes while stopped/crashed are lost. | Execute an **incremental startup reconciliation scan** against persisted baseline metadata when the service starts, plus configurable periodic reconciliation. |
| **Network Shares** | SMB/UNC change notifications are unreliable or unsupported. | Exclude network shares from real-time watching in V1; use explicit/scheduled scans. |
| **Removable Drives** | Open directory handles can block safe USB ejection unless volume-arrival/removal (`WM_DEVICECHANGE` / `RegisterDeviceNotification`) releases handles cleanly. | Do not hold persistent `ReadDirectoryChangesW` watches on removable drives in V1 unless handle-release on eject is implemented; prefer on-insertion/manual scan. |
| **Reparse Points / Symlinks** | `ReadDirectoryChangesW` watches the directory object; opening reported child paths can traverse junctions/symlinks. | Always open reported files with `CreateFile` + `GetFinalPathNameByHandle` containment verification inside the watched root (§7.3). |
| **Resource Consumption** | High-churn folders (e.g., browser caches, build dirs) cause excessive scan queues. | Support configurable path/extension exclusion lists and debounce/coalesce rapid write events before queuing scans. |

---

## 3. Validation Requirements (`NOT EXECUTED`)
1. Test `LocalService` startup, CNG machine-protected key isolation, and `\\.\pipe\wryaith_agent` ACL/SID/Authenticode checks on Windows 11.
2. Test `ERROR_NOTIFY_ENUM_DIR` overflow recovery, service-restart catch-up reconciliation, and symlink-escape rejection.
