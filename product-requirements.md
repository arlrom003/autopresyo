# Product Requirement Document

Version 0.2 | Proposal-aligned baseline | 2026-12-08

## Objective

Help Philippine users understand used-car asking prices through searchable records, statistics and predictions. Show coverage, provenance and uncertainty. Predictions are not inspections or guaranteed sale values.

## Core requirements

| ID | Requirement | Acceptance criteria |
| --- | --- | --- |
| A01 | Vehicle data | Admin enters/corrects records; public filters cover brand/model, year, mileage, fuel, transmission, location, asking price and available tags |
| A02 | Imports | Preview CSV errors/duplicates, explicitly commit valid rows, download row errors; repeated commits do not duplicate observations |
| A03 | Quality | Normalize names/units, preserve unknowns/dates, quarantine invalid rows and flag outliers with audit reasons |
| A04 | Price analysis | Mean, median, observed min/max and unique vehicle count show price type, filters, date and dataset version |
| A05 | Comparisons | Compare up to three cohorts under shared year/mileage/location constraints with counts and sparse-data warnings |
| A06 | Trends | Monthly dated prices use latest observation per vehicle/month; show coverage and gaps |
| A07 | Estimation | Member receives asking estimate, calibrated range, support level, model version and data cutoff, or insufficient_data |
| A08 | Price check | Optional asking price returns PHP and percentage difference from estimate without asserting bargain/defect |
| A09 | Factors/evaluation | Analyst sees held-out MAE/RMSE in PHP, R-squared, MAPE definition, counts, baseline comparison and feature importance method |
| A10 | Model governance | Admin trains, reviews, approves, activates and rolls back; predictions link exact model/dataset versions |
| A11 | Reports | Analyst queues filtered dated PDF, tracks state and downloads authorized archived output |
| A12 | Access | Server enforces public/member/analyst/admin roles; contacts/raw files/artifacts remain private |
| A13 | Filipino disclosures | Seller/source reports support yes/no/unknown and explanations; initial model excludes these unverified features |
| A14 | Scheduling | Source imports and quarterly candidate training prevent overlap, expose failures and require reviewed promotion |

## Data policy

Initial target is PHP asking price from permitted Philippine sources. Sale observations require evidence and a separate target. Accept zero mileage and positive prices. Manual entry can substitute for feeds; scraping permission is not assumed. Unknown observation dates stay unknown, never replaced by import date for historical analysis.

Initial configurable public suppression minimum: 10 unique vehicles per cohort/trend point. This is a disclosure rule, not proof of statistical reliability. Prediction support thresholds are validated and versioned separately. No acceptable active model means prediction unavailable.

## Scope and release

A01-A14 form the proposal-complete core. A basic local marketplace posting and private buyer/seller inbox now exists as an early extension. Saved cars, auctions, financing, checkout and inspection booking follow later. Admin data curation stays core.

Track import quality, coverage, prediction availability, held-out error, interval coverage, report success and latency. Agree numerical quality limits from pilot baselines before promotion. Release requires representative authorized data, untouched holdout evaluation, documented limitations, access checks, backup recovery and demonstrated A01-A14. Sample data and unmeasured results must be identified honestly.
