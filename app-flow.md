# App Flow

Version 0.2 | Proposal-aligned journeys | 2026-12-08

## Implemented local marketplace journey

In the current React app, a visitor opens **Buy & sell** → signs up with a buyer or seller account type → confirms email if Supabase requires it → signs in. A seller posts a car with up to five photos, price, mileage, transmission, fuel type, location and description; **My cars** permits editing, photo replacement and withdrawal. A visitor opens **View car details** for a shareable page with photos, seller claims, a personal buyer checklist, and research asking-price context when at least 10 comparable research listings exist. A buyer chooses **Contact seller** on an active seller-owned listing, sends a message, and both participants read/reply in **Messages**. A third account cannot open the thread. The 51 research listings in Market data remain separate because their posters have no verified Auto Presyo account. The **Price estimate** screen presents the trained academic model with its validation error and limits.

## Routes

| Route | Access/purpose |
| --- | --- |
| / | Public dashboard and price-check entry |
| /vehicles and /vehicles/:id | Public record browsing/details; not guaranteed live inventory |
| /estimate | Member estimate form/result |
| /compare and /trends | Public cohort comparisons/monthly history |
| /analysis/factors | Analyst importance/evaluation |
| /reports and /reports/:id | Analyst own jobs/downloads |
| /admin/vehicles | Admin entry, corrections and exclusion |
| /admin/imports and /admin/imports/:id | Admin preview/commit/results |
| /admin/models and /admin/models/:id | Admin candidate review/activation/rollback |
| /admin/users | Admin roles/status |
| /sign-in, /privacy, /terms | Account and policies |

## User journeys

Buyer/seller: dashboard → select cohort/vehicle filters → inspect prices/counts → browse or compare → enter estimate → sign in → explicitly predict → result/range/version/cutoff OR insufficient-data reason. Optional asking price produces numerical comparison, not a bargain guarantee.

Analyst: select cohort/date window → inspect trend gaps/counts → review factors/metrics → request PDF → queued/running → ready download OR failed/retry. Report preserves its original filter snapshot.

Admin import: register permission → upload/map CSV → validate → preview counts/errors → correct or explicitly commit → committed results/dataset version. Repeated commit returns same job. Commit requires unchanged source/file/mapping preview hash. Failed previews never enter public analytics.

Admin model: freeze dataset → train → review baseline/ensemble/interval metrics → approve → health-check → activate atomically. Failed load preserves old model. Rollback selects a previously approved compatible artifact with reason. Quarterly scheduled training creates candidates only.

## States and errors

Jobs: queued → running → succeeded/failed; queued may cancel; failures may retry within limits. Imports: uploaded → validating → preview_ready → committing → committed, plus failed/cancelled paths. Models: training → evaluated → approved → active → retired; rejected cannot activate.

Preserve URL filters and unsent inputs through reload/sign-in. Never auto-commit/predict/activate after login. Handle loading, empty/sparse data, invalid CSV, stale preview, denied access, model outage, failed jobs and expired downloads explicitly. The basic marketplace posting/contact flow above is implemented locally; advanced marketplace features remain outside the proposal core.
