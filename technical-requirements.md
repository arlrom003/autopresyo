# Technical Requirement Document

Version 0.2 | Proposed architecture | 2026-12-08

## Components

React/TypeScript with Tailwind/Recharts calls FastAPI. API accesses PostgreSQL and a private Python inference service. Separate worker processes handle imports, training and PDF reports using private S3-compatible storage. Docker Compose on a Linux VPS exposes only HTTPS ingress; DB/inference/worker ports remain private. Confirm supported package versions during implementation.

Python stack: pandas, NumPy, scikit-learn, XGBoost and trusted internal joblib artifacts. One worker polls durable DB jobs using leases, heartbeats, bounded retries and timeouts. Cron enqueues unique scheduled runs. Training cannot block API/inference processes; apply resource limits. Auth and storage providers remain open decisions.

## Data pipeline

CSV upload → mapping → validation preview → explicit commit → immutable observations → versioned dataset → analytics/training. Initial limits: 20 MB/50,000 rows, configurable after profiling. Process in batches outside requests. Require permission metadata, declared currency/units and source keys. Standardize aliases; quarantine invalid rows; review outliers rather than silently removing them.

Deduplicate source observation keys and group defensible repeat-vehicle identities across sources. Review uncertain matches. Preserve hashes, transformations, dates and exclusions. Unknown observed_at cannot become import time. Dataset manifests freeze features/targets so later corrections cannot change existing model lineage.

## ML

Initial target: asking price. Features: brand/model, year or derived age, mileage, fuel, transmission and supported location. Age uses observation date during training and request date at inference. Avoid division by zero for age-derived features. Exclude asking price itself, contacts and Filipino condition tags from features.

Compare cohort-median/linear baselines, Random Forest, gradient boosting/XGBoost and voting or stacking ensemble. Fit preprocessing inside folds. Use chronological grouped vehicle splits, purging groups crossing boundaries; reserve calibration data and untouched final holdout. Never tune on final holdout. Document per-cohort errors and boundaries.

Calibrate a 90% prediction interval using held-out residuals or another validated method. Report empirical coverage/width; do not invent a percentage band or call it a confidence interval for the mean. Version support/category/range rules. Unsupported inputs return insufficient_data. Approve against pilot-defined quality limits and baseline results; unacceptable ensemble quality blocks promotion.

Bundle preprocessing, estimator, feature schema, support rules and interval calibration with dataset/version hashes. Load only trusted internal artifacts. Warm/health-check candidate before atomic activation; failure preserves the previous active model. Every estimated result is persisted with exact model version. Explain feature importance as association, not causation.

## Analysis and reports

Cross-sectional statistics use latest eligible observation per vehicle within selected period. Monthly trends use latest per vehicle/month. Separate asking/sale targets, show counts/coverage and leave missing periods as gaps. Held-out permutation importance records method/data version.

Report jobs snapshot filters, dataset/model and aggregates; generate private PDFs with requester/admin access, short-lived links and policy-defined expiry. Monthly report scheduling can use the same pipeline after ownership/scope are configured; no external sending is implied.

## Security, operations and targets

Provider-managed authentication, secure same-origin cookies, CSRF/origin checks, role checks, parameterized SQL and server validation. Admin/analyst assignment is privileged. Public projections omit contacts, raw data and storage keys. Rate-limit estimates/imports/reports; audit corrections, commits and activations. Secrets and personal payloads stay out of general logs.

Store integer centavos and UTC timestamps; display PHP/Asia/Manila. Use migrations, separate credentials, private storage, encrypted transport and backup/restore runbooks. Choose retention policies before launch.

Proposal acceptance targets: p95 vehicle retrieval <200 ms; p95 warm prediction <500 ms; dashboard load <3 seconds. Proposed workload: 100,000 observations, 20 concurrent readers, 5 predictions/second; dashboard at 10 Mbps/100 ms RTT on a documented mobile profile. Gateway timings include DB/inference and prediction logging. Measure cold starts separately. These targets are not measured results.

Implementation checks: permissions, import replay, missing dates, leakage, reproducibility, interval coverage, sparse inputs, rollback, report access and full workflows. No software has been tested in this documentation update.
