# Project handoff

Version 0.3 | Current build and 9 December 2026 demo handoff | 2026-12-08

## Product and basis

Used Car Price and Market Analysis Dashboard with Predictive Price Estimation for the Philippines. Buyers and sellers browse records, compare asking prices and request estimates. Analysts study cohorts and export reports. Admins manage imports, data quality and model releases.

The supplied 14-page academic proposal is the functional basis. Carwow informs browsing clarity; Filipino tags add local context. This version supersedes the marketplace-only baseline. [Alignment review](proposal-alignment-review.md) preserves the earlier findings.

The implemented local marketplace now supports Supabase buyer/seller profiles, private messaging, seller-owned listings with Filipino seller claims, mileage, transmission and fuel type, buyer filters, and up to five photos per car. The local single-photo listing remains readable; its new vehicle details are unknown until the seller edits it. This working slice is still smaller than the proposal's full analytical and admin system.

Seller listings now have shareable detail views with a personal buyer checklist and a research asking-price comparison. The price comparison is shown only for at least 10 records from the latest local snapshot; it is not a sale-price claim or adjusted valuation. The existing 2016 Fortuner seller listing currently matches 10 research records across 2013–2019 and displays a ₱880,000 median asking price as of 2026-12-08.

## Documents

| Document | Purpose |
| --- | --- |
| [Product requirements](product-requirements.md) | Scope, IDs and acceptance criteria |
| [Technical requirements](technical-requirements.md) | Architecture, ML and operations |
| [App flow](app-flow.md) | Routes and journeys |
| [UI/UX brief](ui-ux-design-brief.md) | Screens and interaction |
| [Backend schema](backend-schema.md) | Data, constraints and permissions |
| [API document](api-document.md) | HTTP contract |
| [Implementation plan](implementation-plan.md) | Build sequence and gates |
| [Roadmap](roadmap.md) | Release priorities |

## Working decisions

- Initial prediction target: PHP asking price. Evidenced sale prices stay separate. Listing data cannot establish final transaction value.
- Proposed stack: React/TypeScript, Tailwind, Recharts, FastAPI, PostgreSQL, Python ML, private S3-compatible storage and Docker Compose on a Linux VPS. Separate inference from training/import/report workers.
- Roles: public browsing; verified member predictions; analyst evaluation/reports; admin data/model/user management. Dealer identity alone grants no privileged role.
- Core: imports, cleaning, statistics, comparisons, trends, ensemble prediction, model governance and PDF reports.
- Filipino tags stay source/seller-reported, with unknown preserved. Exclude them from initial ML features unless a later validated dataset supports their use.
- Seller self-posting and inbox are implemented extensions. Saved cars, payments and financing remain later scope.

## Open decisions

Supabase Auth and local-laptop hosting are chosen for this build. Still to decide: permitted long-term dataset and photo rights, analyst/admin assignment, private archive provider, public hosting, retention and backup policy. The current one-day research snapshot cannot support historical price trends.

## Project skills

Use Modern Web Guidance before web implementation and Frontend Design and UI/UX Pro Max for UI work. The local guidance CLI runs through scripts/modern-web-guidance.cmd with telemetry disabled; for example, scripts/modern-web-guidance.cmd search "responsive filter form". Use CodeGraph before code exploration when a .codegraph index exists; none exists at this revision. Headroom was requested but not found locally. Caveman mode: concise replies. No implicit skill installation or indexing.

## Current implementation

- **Research data:** [Facebook sample](data/facebook/README.md) records 63 observed posts, 51 reviewed asking-price listings and 12 excluded/review records. The 51 accepted records are imported into hosted Supabase and have matched photos in a private Storage bucket. Photos and the private export remain excluded from Git; reuse rights remain unverified. The app is prepared to show signed-in users one-hour photo links after the Storage read policy is applied. The Ertiga is recorded at PHP350,000 at the user's direction, with the original `PHP350` source wording and scale flag preserved.
- **Analytics dashboard:** The React app reads the PostgreSQL research snapshot through FastAPI. It supports browsing, photos, make/tag search, sorting, counts, mean/median/range API statistics, and sample-size suppression. Seller-listing detail pages compare asking prices from the latest research snapshot when at least 10 same-family records within ±3 model years match. This is descriptive comparison, not an adjusted valuation.
- **Prediction:** [The model artifact](web/public/prediction-model.json) is a fixed experimental ridge model trained on 40 of the 51 reviewed asking-price records using vehicle family and year. Leave-one-out MAE is PHP109,124 versus PHP326,700 for a median baseline. No seller-owned Buy & sell listing enters training automatically. There is no ensemble, final untouched holdout, calibrated range, inference service or prediction audit log.
- **Marketplace and auth:** Supabase buyer/seller sign-in, one seller-owned photo listing, and buyer/seller messaging were exercised with two real accounts on 8 December 2026. Sellers can post/edit/withdraw listings with mileage, transmission, fuel type, Filipino seller-reported tags and up to five photos. Buyers can filter, open shareable detail pages, use a temporary personal checklist, and contact sellers privately. The public photo endpoint returned JPEG bytes. No passwords or private message text were inspected.
- **Stack and checks:** React/TypeScript with custom CSS, FastAPI, PostgreSQL, Supabase Auth and Docker Compose run locally. Automated API/integration tests, the frontend build, and desktop/phone browser checks passed for the implemented flows. The API and frontend are available locally at ports 8000 and 5173; Compose serves the built app at port 8080. No public deployment exists.

## Proposal gap and 9 December demo checkpoint

The proposal is **partially implemented**. CSV import preview/commit and data-quality management, historical trends, factor importance, ensemble prediction with a validated range, model registry/logged predictions, analyst/admin workflows, PDF archive and measured performance targets remain unbuilt. The current dataset is a single observed snapshot; do not draw a historical trend from it or describe the model as production-ready. [Proposal alignment review](proposal-alignment-review.md) and [implementation plan](implementation-plan.md) list the full scope.

For the 9 December academic presentation, demonstrate the real-data path: research dashboard → vehicle details and sample counts → experimental price estimate and its MAE/limits → seller-listing asking-price comparison. State the missing proposal modules openly. If implementation time remains, prioritize a reproducible import validation workflow and model/API result path; do not replace the honest sparse-data states with invented results. Run the API tests, frontend build and a local browser smoke check before presenting. Keep a local copy of the private dataset/photos and the model artifact on the laptop; the public GitHub checkout alone does not include the research records.

## Sources

Local basis: C:/Users/arlro/Downloadsbading/Used_Car_Price_Market_Dashboard_Proposal_A4.pdf, all 14 pages, October 2026 proposal. [Carwow](https://www.carwow.co.uk/) provides browsing reference. [Filipino listing examples](https://www.reddit.com/r/CarsPH/comments/1svz388/swap_sa_motor_freon_lang_kulang_paso_rehistro/) establish vocabulary usage only.
