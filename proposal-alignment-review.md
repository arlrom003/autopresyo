# Proposal alignment check

> Resolution update, 2026-12-08: All nine project documents have been revised to version 0.2 with analytics, prediction, data ingestion and reports as core scope. Findings below describe the historical version 0.1 comparison. Use handoff.md and the version 0.2 documents for current implementation guidance. This resolves documentation scope only; no software compliance is claimed.

Review date: 2026-12-08. Basis: Used_Car_Price_Market_Dashboard_Proposal_A4.pdf, all 14 pages. Compared against the nine version 0.1 Markdown documents in this workspace. This is a document review, not a software verification or an approval of the proposal's technical assumptions.

## Main finding

The proposal defines a **Used Car Price and Market Analysis Dashboard with Predictive Price Estimation**. The current documentation defines a listings-and-inquiries marketplace and explicitly excludes automated valuations. The documents therefore do not yet satisfy the proposal. The earlier marketplace baseline was written before this proposal was provided.

Use the proposal as the functional baseline. Preserve Carwow-inspired vehicle browsing and Filipino condition disclosures as the user-facing experience around price analysis. Messaging, saved cars and elaborate marketplace operations should not displace the required data pipeline, prediction service, analytics and reporting work.

## Scope traceability

| Proposal requirement | PDF pages | Current documentation | Required alignment |
| --- | --- | --- | --- |
| Import CSV and manage vehicle records | 5, 9–10, 12 | Seller entry only | Add admin import preview, validation, commit, batch status and error download |
| Clean, standardize, deduplicate and flag outliers | 3, 5, 9, 12 | Basic form validation | Add repeatable ETL rules, provenance and data-quality reporting |
| Mean, median, price range and counts by vehicle cohort | 5, 10 | Absent | Add price-analysis endpoints and dashboard cards/charts |
| Brand/model comparison | 4–6, 10, 13 | Search filters only | Add comparable-cohort comparison with sample counts |
| Time trends | 6, 9–10, 13 | Absent | Store dated price observations and aggregate by period |
| Predict price and range; compare asking price | 6, 10, 12 | Explicitly excluded by PRD | Make prediction a core feature; specify insufficient-data behavior |
| Ensemble regression | 2, 10, 12 | Absent | Train baselines and evaluate a voting or stacking ensemble |
| Feature importance and model metrics | 6, 10, 13 | Absent | Add analyst/model views and reproducible evaluation artifacts |
| Version registry and logged predictions | 3, 9, 13 | Absent | Add model registry, dataset versions and prediction audit records |
| PDF reports and cloud archives | 6, 9–10, 13 | Absent | Add report job, download authorization and storage lifecycle |
| Public users, analysts/dealers and admins | 6–7, 13 | Member/owner/admin only | Add analyst permissions; dealer identity alone must not confer privileged access |
| React, FastAPI, Python ML, PostgreSQL, Docker Compose | 10–11, 14 | Next.js/Supabase-only server | Align service boundaries; retain React-based UI if desired, add Python API and separate prediction/training process |
| Search <200 ms, prediction <500 ms, page load <3 s | 3, 13 | Different performance targets | Record proposal targets with workload/percentile definitions and measure before claiming compliance |
| Scheduled imports and retraining | 2, 12–13 | Absent | Define scheduler, job ownership, failure handling and model promotion gates |

## Revised core journeys

1. Buyer/seller: browse vehicle data → view cohort statistics → enter vehicle details → receive estimate, supported range, data date and model version → compare with asking price.
2. Analyst: choose comparable cohorts and time period → inspect statistics/trends and sample sizes → review factor importance and model metrics → generate/download a report.
3. Admin: upload permitted dataset → preview validation and duplicates → commit clean records → inspect batch results → train/evaluate candidate model → approve activation or roll back.
4. Optional marketplace extension: publish a seller listing with condition disclosures → browse/filter → contact seller. Build after the proposal's required analytical journey works.

## Keep the Filipino tags

Retain “Malamig aircon,” “Walang kalampag,” “Walang blow-by,” “Walang talsik,” “Casa-maintained” and document-availability labels as seller-reported disclosures. Keep yes/no/unknown and source provenance. Do not convert unknown to a healthy-engine value, or use tag presence as inspection evidence.

For ML, include these fields only when training data captures comparable definitions with adequate coverage. Otherwise show them as listing context and exclude them from model inputs. Explain that the estimate may not account for unverified condition claims; never invent a price premium for a tag.

## Gaps within the proposal that need concrete definitions

- **Asking versus sale price:** The proposal mentions both. Store price_type and source evidence. Train and evaluate separate targets or deliberately select one; an asking-price model must be labeled estimated asking price, not final transaction value. A seller marking a car sold does not establish the sale price.
- **Historical trends:** A snapshot cannot establish price changes over time. Track observed_at, listed_at when known, source identity and price observations. Do not treat import date as historical listing date. Show collection coverage and cohort sample counts.
- **Duplicate leakage:** Keep the same car and repeat listings in the same evaluation partition. Fit preprocessing inside training folds, then evaluate the chosen pipeline on an untouched holdout. Document time/source-based splits and compare against a simple cohort-median baseline.
- **Price ranges and confidence:** Define a calibration method and assess interval coverage on held-out data. Do not present an arbitrary percentage band as a statistical confidence interval. Unsupported/unseen inputs should return an insufficient-data result.
- **Feature importance:** Explain model associations, not causal effects. Record the method and evaluation dataset; correlated features can distort importance rankings.
- **Model governance:** Version dataset, preprocessing and model together. Select candidates using held-out metrics; scheduled training must not automatically replace a better deployed model. Permit rollback and preserve prediction-to-model linkage.
- **Metric definitions:** Report MAE/RMSE in PHP, R² and MAPE with explicit zero/near-zero handling, dataset size, split dates and per-cohort results. Never fabricate accuracy targets or achieved scores.
- **Data collection:** Record source permission/license, import provenance and accepted/rejected/duplicate counts. Do not infer authorization to scrape from a reference to external marketplaces.
- **Operations:** Choose S3 or another archive provider, define report access/expiry, resource limits for training, job retries and backup recovery. Quarterly retraining in the proposal is the initial planned cadence; data imports have a separate configurable schedule.

## Changes needed in the nine documents

| Document | Revision needed |
| --- | --- |
| handoff.md | Make proposal title/objective primary; identify marketplace features as extensions; point to this review |
| product-requirements.md | Replace the valuation exclusion; add ingestion, analysis, comparison, prediction, trends, factors, reporting and model governance acceptance criteria |
| technical-requirements.md | Specify React UI → FastAPI API → PostgreSQL plus isolated Python inference/training, scheduler, archive storage and measured proposal performance targets |
| app-flow.md | Add dashboard, estimate, compare, trends, analyst reports, import management and model-management journeys and failure states |
| ui-ux-design-brief.md | Prioritize price checking and charts; show source/date, price type, sample count, model version, range meaning and sparse-data states |
| backend-schema.md | Add import batches/row errors, source records, price observations, cohort aggregates, dataset/model versions, predictions and report jobs; retain optional marketplace entities separately |
| implementation-plan.md | Build data infrastructure → prediction engine → analysis modules → dashboard/reports, with evaluation and access gates |
| api-document.md | Define /vehicles, /predict-price, /model-info, /trends, comparison/statistics, import jobs, model promotion and report-generation contracts |
| roadmap.md | Move the proposal's analytics/ML/reporting into the core release; put marketplace messaging and commercial additions after it |

## Recommended implementation sequence

1. Data/schema/imports: define target price type and dataset permissions; implement cleaning and reproducible dataset snapshots.
2. Prediction: establish baseline, train/evaluate ensemble, calibrate ranges, version artifacts and expose inference with unsupported-input handling.
3. Analysis: implement cohort statistics, comparisons, dated trends and documented feature importance.
4. Dashboard/reports: integrate browsing, estimate UI, analyst views, model/admin operations and PDF archives; verify targets under a documented load.
5. Marketplace extensions: add seller posting/contact features according to remaining capacity while retaining the Filipino disclosure vocabulary.

The nine documents remain the previous marketplace baseline until revised. This review records the proposal-based direction and prevents treating the old implementation plan as proposal-complete.
