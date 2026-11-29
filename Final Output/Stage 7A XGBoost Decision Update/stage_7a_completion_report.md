# Wryaith — Stage 7A Completion Report (XGBoost Training Decision)

**Date:** 29 November 2026  
**Task Type:** Documentation-Only Decision Record Update  
**User-Approved Decision:** `"For Wryaith, my XGBoost decision is: train."`

---

## 1. Decision Recorded
- **APPROVED:**
  - XGBoost model training is **APPROVED** for Wryaith.
  - XGBoost integration into Wryaith V1 is **APPROVED**.
  - Developing the training and evaluation pipeline is part of V1 development.
- **UNDECIDED (Explicitly Preserved):**
  - XGBoost's `REQUIRED` vs. `OPTIONAL` scan-stage status (`DEC-2B` Profile A vs. B vs. C) remains **`UNDECIDED`**. Approval to train and integrate XGBoost does **not** make it mandatory for every scan.

## 2. Architectural Consequences Recorded (`PROPOSED` / `NEEDS DECISION` — No Invented Figures)
1. Malware and benign dataset preparation and provenance (`PROPOSED` / `NEEDS DECISION`).
2. Feature extraction and `feature_schema_version` compatibility between training and inference (`PROPOSED`).
3. Strict training, validation, and independent test separation without sample/leakage overlap (`APPROVED` principle per PRD §7.3).
4. Model evaluation using precision, recall, false-positive rate (FPR), and false-negative rate (FNR) separately (`APPROVED` principle per PRD §7.3; acceptance thresholds `NEEDS DECISION`).
5. Model artifact (`joblib`) and version management (`model_versions` `PROPOSED`).
6. Model activation and rollback (`PROPOSED`).
7. Inference integration with the shared Security Intelligence Engine (`APPROVED` V1 integration).
8. CPU, RAM, and inference-time resource considerations (`PROVISIONAL` / `NEEDS DECISION`).
9. Separation of ML predictions from confirmed malicious evidence (`APPROVED`: `raw_score` in `detection_data`, never uncalibrated `confidence`, and model prediction alone is not confirmed malware).
10. Compatibility between model versions and feature-extractor versions (`PROPOSED`).

## 3. Exact Files Changed & Unchanged
- **Updated (3 files):**
  - [master_architectural_decision_register.md](file:///D:/Wryaith%20New/Final%20Output/Stage%206%20Decision%20Package/master_architectural_decision_register.md)
  - [issue_2_final_decision_packages.md](file:///D:/Wryaith%20New/Final%20Output/Stage%206%20Decision%20Package/issue_2_final_decision_packages.md)
  - [user_approval_register.md](file:///D:/Wryaith%20New/Final%20Output/Stage%206%20Decision%20Package/user_approval_register.md)
- **Created (1 file):**
  - [stage_7a_completion_report.md](file:///D:/Wryaith%20New/Final%20Output/Stage%207A%20XGBoost%20Decision%20Update/stage_7a_completion_report.md)
- **Unchanged:**
  - `Final Output\architecture.md` (verified unchanged: SHA-256 `8383712B46503148E0A5503DFAAC88B37408C601372FE46B8EF90E93BC70063C`, LastWriteTime `2026-11-29 18:48:07`).
  - All original source documents (`Knowledge/`, `PRD/`, `Problem Register/`, `Previous Architecture/`), Stage 1–5 documents, and all other Stage 6 documents.

## 4. Remaining Unresolved Decisions
- `DEC-2B` (`REQUIRED` vs. `OPTIONAL` V1 engines — Profile A/B/C, including XGBoost's stage requirement status).
- `DEC-GAP01` (Option 2 vs. Option 1), `DEC-2A`, `DEC-2C`, `DEC-2D`, `DEC-CLAM`, `DEC-WIN`, `DEC-P013`, `DEC-PGSQL` / `DEC-REM` (`NOT EXECUTED`), and XGBoost dataset provenance / evaluation acceptance thresholds (`NEEDS DECISION`).

