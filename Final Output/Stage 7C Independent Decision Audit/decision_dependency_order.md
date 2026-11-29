# Wryaith — Decision Dependency Order

**Date:** 29 November 2026

```text
  [Group A — Independent Decisions (Approve First, Any Order)]
   ├── DEC-2A (Independent attempt_id + GAP-7C-02/03)
   ├── DEC-2C (Transactional cancel_scan_job + GAP-7C-04)
   ├── DEC-2D (Trusted-wrapper + SQL integrity + GAP-7C-05)
   ├── DEC-CLAM (105M + AlertExceedsMax yes + Limits.Exceeded -> ERROR)
   └── DEC-WIN (LocalService + ReadDirectoryChangesW + GAP-7C-06)
          │
          ▼  (Once DEC-2A is decided)
  [Group B — Engine Policy (Needs User Choice)]
   └── DEC-2B (Choose Profile A, B, or C; define OPTIONAL = invoked by default per GAP-7C-01)
          │
          ▼  (Once DEC-2A & DEC-2B are decided)
  [Group C — Persistence Transaction Model]
   └── DEC-GAP01 (Choose Option 2: record_stage_result + finalize_job_attempt, or Option 1)
          │
          ▼  (Once Groups A–C are approved)
  [Group D — Architecture Update & Runtime Validation]
   ├── Update Final Output\architecture.md (per architecture_change_impact_map.md)
   ├── Execute DEC-PGSQL (PG-01..11 as wryaith_app_user) & DEC-P013 schema audit
   ├── Execute live ClamAV 100 MiB & Windows 11 LocalService tests
   └── Finalize DEC-XGB-THRESH (dataset provenance & eval thresholds) before promoting XGBoost to REQUIRED
```

