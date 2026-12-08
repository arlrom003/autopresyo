# Implementation Plan

Version 0.2 | Dependency order; dates uncommitted | 2026-12-08

## Phase 1: infrastructure and data

Confirm authorized sources, asking-price target, coverage/providers and operating owners. Scaffold React/FastAPI/PostgreSQL/inference/worker containers, migrations, authentication and roles. Build catalogs, source registry, manual data entry, CSV mapping/preview/commit, errors, cleaning, deduplication and outlier review. Freeze dataset manifests and observations.

Gate: fresh setup works; retries do not duplicate observations; unknown dates stay unknown; files remain private; counts reconcile. Covers A01-A03, A12-A13.

## Phase 2: prediction engine

Profile coverage and define chronological/grouped splits without repeat-vehicle leakage. Train median/linear baselines and candidate ensemble with fold-local preprocessing. Calibrate interval separately. Evaluate untouched holdout and record PHP errors, MAPE policy, coverage/width and cohort limitations. Bundle artifact/preprocessing/schema; implement logging, support checks, approval/activation and rollback.

Gate: reproducible candidate and valid baseline/holdout comparison; pilot-defined quality limits reviewed; unsupported inputs produce insufficient_data; failed activation preserves old model. Covers A07-A10. Inadequate data remains a recorded blocker, not invented success.

## Phase 3: analysis modules

Build latest-per-vehicle statistics, comparable cohorts, monthly trends, sample suppression and documented importance. Share filter/aggregation definitions across endpoints. Schedule approved-source imports and quarterly candidate training using durable jobs; no automatic promotion.

Gate: aggregates reconcile with source calculations; repeats do not inflate counts; asking/sale remain separate; historical gaps remain visible. Covers A04-A06, A09, A14.

## Phase 4: dashboard and reports

Build responsive dashboard, record browsing/detail, price-check result, comparison/trends, analyst/admin workflows and PDF job/archive views. Add Filipino glossary/provenance and sparse/error states. Use Modern Web Guidance before web implementation and Frontend Design for visual choices.

Gate: complete import → dataset → reviewed model activation → member estimate → analyst report journey. Verify permissions/file isolation, job retries, keyboard/mobile use, PDF readability, backup restore and measured performance targets. Demonstrate A01-A14 end to end.

## Delivery evidence

Provide migrations, seed/import template, environment examples without secrets, reproducible training/evaluation commands, metrics, API examples, scheduler/runbook, rollback/restore instructions and acceptance results. Choose retention/privacy policies before public launch. No unmeasured accuracy/performance claims. Update contracts/docs together. Marketplace extensions follow the analytical core.
