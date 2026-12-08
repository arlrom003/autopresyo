# Project handoff

Version 0.2 | Proposal-aligned baseline | 2026-12-08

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
- Seller self-posting, inbox, saved cars, payments and financing are later scope.

## Open decisions

Choose brand/domain, permitted datasets, coverage, auth/storage/hosting providers, analyst access policy and retention periods. Representative data determines whether useful historical trends and defensible predictions are possible. No accuracy or delivery date is promised.

## Project skills

Use Modern Web Guidance before web implementation and Frontend Design and UI/UX Pro Max for UI work. The local guidance CLI runs through scripts/modern-web-guidance.cmd with telemetry disabled; for example, scripts/modern-web-guidance.cmd search "responsive filter form". Use CodeGraph before code exploration when a .codegraph index exists; none exists at this revision. Headroom was requested but not found locally. Caveman mode: concise replies. No implicit skill installation or indexing.

## State and next step

The first local dashboard release is implemented in dashboard/ and reads the real sample exports directly. It includes listing photos, search, make/tag filters, sorting, and sample-wide price summaries. A trained experimental ridge candidate now estimates PHP asking prices for seven observed vehicle families within their observed year ranges. It was trained on 40 real records; leave-one-out MAE is PHP109,124 versus PHP326,700 for a median baseline. The candidate has no separate final holdout or calibrated interval and is not approved as a production valuation. The separate React/FastAPI/PostgreSQL slice below now works locally; no public deployment exists. Scheduled imports and quarterly candidate retraining are application jobs, not chat automations. Promotion requires admin review.

Data checkpoint: the user requested collection before dashboard implementation and then signed in for continued review. [Facebook sample](data/facebook/README.md) now contains 63 observed posts, 51 normalized asking-price samples, and 12 excluded/review records in CSV/JSON. The latest 11 Fortuner additions each have a full asking price and matched photo; one of these ads was marked sold at observation and retains its historical asking-price label. The Ertiga remains recorded as PHP350,000 at the user’s direction, with its original `PHP350` display and scale-interpretation flag preserved. [Searchable tag candidates](data/facebook/tag-candidates.json) preserve Filipino/English aliases and seller-claim provenance. The Fortuner family has 15 records. Its leave-one-out MAE is PHP173,935 on this snapshot, compared with PHP304,398 on the earlier four-record snapshot; neither figure establishes future accuracy. Historical trends remain unsupported. The user has authorized building the full proposal system, with Supabase Auth and local laptop deployment first.

Photos for all 51 accepted records were saved locally under `data/facebook/photos/` and linked to their source records (51 photos total). Photo reuse rights are unverified; this dataset remains local.

The full-proposal build has begun in `server/`, `web/`, and `compose.yaml`. The starter PostgreSQL schema and seed job import the 51 reviewed records; FastAPI exposes public listing/detail/statistics reads, Filipino seller-tag filters, and a Supabase-protected identity endpoint, and the React app consumes them. Email/password sign-in and sign-up UI is present. A WSL Docker Engine hosted the local PostgreSQL integration run; API data checks and the React listing/tag filter/detail/photo browser check passed. The frontend build, six unit checks, and Compose configuration pass. Supabase Auth was reachable and rejected missing/invalid tokens; a real account sign-in has not yet been tested. Three genuine React screenshots are in `docs/screenshots/`. Imports, governed predictions, reports, scheduled jobs, admin/analyst workflows, and deployment remain unbuilt; see `server/README.md` for current scope.

Buyer/seller checkpoint: Supabase accounts can choose buyer or seller after sign-in. Seller-owned listings and private conversations are stored in PostgreSQL; a buyer can contact a seller from a seller-owned listing, and both can reply in Messages. The live two-account flow passed: one Buyer and one Seller profile, one active listing with a saved photo, one conversation, and one message from each role were observed. The public photo endpoint returned JPEG bytes. The integration check also exercised seller posting, buyer contact, seller reply and third-account denial with temporary test identities; the temporary records were removed. No passwords or private message text were inspected. The 51 Facebook research listings cannot be messaged within Auto Presyo because no seller account has claimed them. The marketplace empty-state capture is in `docs/screenshots/03-react-marketplace.png`.

Next implementation checkpoint: seller photo upload, detail editing, and withdrawal are implemented with ownership checks and local media storage. The PostgreSQL integration test covers a valid photo, invalid image, buyer denial, editing, withdrawal and private messaging. The React **Price estimate** screen uses an exact copy of `dashboard/model.json`; its output is explicitly experimental and has no calibrated interval. The browser check captured `docs/screenshots/04-react-prediction.png`. The live two-account message exchange is verified as described above.

## Sources

Local basis: C:/Users/arlro/Downloadsbading/Used_Car_Price_Market_Dashboard_Proposal_A4.pdf, all 14 pages, October 2026 proposal. [Carwow](https://www.carwow.co.uk/) provides browsing reference. [Filipino listing examples](https://www.reddit.com/r/CarsPH/comments/1svz388/swap_sa_motor_freon_lang_kulang_paso_rehistro/) establish vocabulary usage only.
