# Wryaith — `GAP-7C-01` Resolution: XGBoost `OPTIONAL` vs. `DISABLED` & V1 Policy Model

**Date:** 29 November 2026  
**Status:** Training & V1 Integration = **`APPROVED`** (Stage 7A) | Stage Requirement (`REQUIRED` vs. `OPTIONAL`) = **`UNDECIDED`** | Policy Distinction & Threshold Framework = **`PROPOSED`**

---

## 1. Exact Three-Way Stage Mode Distinction (`PROPOSED`)

| Stage Mode | Scheduled & Invoked? | Effect of Stage Failure / Timeout / Unavailability |
|---|---|---|
| **`REQUIRED`** | Yes, on every job using this profile. | Forces `completeness = 'PARTIAL'` and `lifecycle_state = 'FAILED'`; **blocks `BENIGN`** (`verdict = 'UNKNOWN'` unless another stage confirmed `MALICIOUS`). |
| **`OPTIONAL`** | **Yes — enabled and invoked by default** on every eligible V1 scan when the model is healthy. | Recorded in `scanner_stage_results` (`FAILED`/`TIMED_OUT`/`UNAVAILABLE`), **does not** invalidate `completeness = 'COMPLETE'` if all `REQUIRED` stages succeed, and **does not** block `BENIGN`. |
| **`DISABLED`** | **No** — deliberately skipped for this profile. | Recorded as `'SKIPPED'` (or omitted per profile) and never blocks `COMPLETE` or `BENIGN`. |

**Why This Resolves `GAP-7C-01`:** Under Profile B (`ClamAV + YARA` `REQUIRED`, `XGBoost` `OPTIONAL`), XGBoost **is** actively trained, integrated, and invoked on V1 scans—it is **not** disabled or postponed.

---

## 2. How Optional-Stage Outputs Affect Completeness & Verdict

- **Optional XGBoost fails/times out:** `scanner_stage_results` records `status = 'FAILED'` (or `'TIMED_OUT'`). If `ClamAV` and `YARA` (`REQUIRED`) succeeded with no malware, `completeness = 'COMPLETE'`, `lifecycle_state = 'COMPLETED'`, `verdict = 'BENIGN'`.
- **Optional XGBoost produces a `SUSPICIOUS` / elevated score:** Per PRD §5.5 (`APPROVED`), a model prediction alone is **not** automatically confirmed `MALICIOUS`. Raw `raw_score` is stored in `detection_data` (never mislabeled as calibrated `confidence` without calibration). Whether an elevated ML score sets `verdict = 'SUSPICIOUS'` (for analyst review) is governed by the future Detection Policy Layer.
- **Confirmed `MALICIOUS` from ClamAV/YARA:** Always preserves `verdict = 'MALICIOUS'` regardless of XGBoost's outcome.

---

## 3. XGBoost V1 Architectural Requirements (`APPROVED` Direction / `NEEDS USER DECISION` Thresholds)

- **Dataset & Labels:** Curated benign + malicious datasets (e.g., EMBER/BODMAS per PRD §7.2) with documented provenance and label quality (`NEEDS USER DECISION`).
- **Train/Validation/Test Separation:** Strict zero-overlap split (`APPROVED` principle per PRD §7.3).
- **Feature Extraction & Versioning:** `feature_schema_version` enforced compatible with `model_versions.feature_schema_version` before inference (`PROPOSED`).
- **Training Reproducibility:** Fixed seeds, logged hyperparameters, `joblib` artifact + SHA-256 checksum (`PROPOSED`).
- **Evaluation Metrics:** Precision, recall, FPR, and FNR measured separately (`APPROVED` principle per PRD §7.3). **Exact numeric acceptance thresholds are `NEEDS USER DECISION`** (selected via ROC/PR trade-off analysis on the held-out test set, never invented).
- **Registry, Activation & Rollback:** `model_versions` registry supporting atomic activation and instant rollback (`PROPOSED`).
- **CPU, RAM & Latency Budgets:** Bounded per-worker inference timeout and memory (`PROVISIONAL` pending benchmark).

