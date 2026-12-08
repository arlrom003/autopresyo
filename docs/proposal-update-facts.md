# Verified facts for the proposal update

Checked against the local project on **8 December 2026**. The academic demo exists in `dashboard/`; a separate React/FastAPI/PostgreSQL implementation slice has now begun. The proposal's larger production system remains incomplete.

## Assumption A2: dataset

**Replacement text:** A small, real Philippine used-car listing dataset now exists. It was manually observed from the user-selected public Facebook groups [PANGASINAN USED CAR SALE](https://www.facebook.com/groups/123677288279079/) and [Pampanga Car Buy & Sell](https://www.facebook.com/groups/PampangaCarBuyandSell/) through the signed-in browser. It is a bounded snapshot, not a complete group scrape or a representative Philippine market dataset.

| Dataset fact | Verified value |
| --- | ---: |
| Observed source records | 63 |
| Accepted records with an asking price | 51 |
| Excluded or awaiting review | 12 |
| Accepted records with a locally saved matching photo | 51 of 51 |
| Toyota Vios accepted records | 15 |
| Toyota Fortuner accepted records | 15 |
| Observation date | 8 December 2026 |
| Dataset version | `facebook-public-sample-2026-12-08-v6` |

The dataset is stored in [`data/facebook/source-records.json`](../data/facebook/source-records.json). The reproducible accepted export is [`data/facebook/listings-demo.json`](../data/facebook/listings-demo.json), with a CSV copy beside it. [`data/facebook/manifest.json`](../data/facebook/manifest.json) records counts, the source hash, and limits. [`data/facebook/README.md`](../data/facebook/README.md) explains collection and review. Photos are in [`data/facebook/photos/`](../data/facebook/photos/). The export script reads the reviewed local source file; it does not scrape Facebook.

Prices are **seller asking prices**, not verified sale prices or appraisals. Four accepted ads were marked sold when observed but retain their displayed historical asking price. One Ertiga price is a project-owner-authorized interpretation of a `PHP350` card as PHP350,000 and remains flagged. Seller condition statements and Filipino tags are unverified claims. Photo reuse rights have not been established; the sample is kept local.

**Scope note:** This dataset supports a classroom browsing dashboard and an experimental prediction exercise. It does not establish reliable historical trends, a nationwide market estimate, or production model accuracy.

## Technology stack: proposed versus built

| Layer | Proposal recommendation | Current local demo |
| --- | --- | --- |
| Frontend | React/TypeScript with Tailwind and Recharts | Static HTML, CSS and vanilla JavaScript in [`dashboard/`](../dashboard/) |
| API | FastAPI | No API; the browser loads local JSON files |
| Database | PostgreSQL | No database; reviewed JSON and CSV files |
| Modeling | Python ML service and training workflow | Python 3 with NumPy; [`scripts/train_demo_prediction.py`](../scripts/train_demo_prediction.py) writes a static [`dashboard/model.json`](../dashboard/model.json) artifact |
| Local serving | Docker Compose and service containers | Python standard-library `http.server` on `127.0.0.1:8765` |
| Deployment | Linux VPS with HTTPS and private services | Local laptop only; no deployment |
| Reports | Worker-generated PDF reports and private archive | No report worker, PDF export, or archive |

**New implementation slice:** [`web/`](../web/) now has a React/TypeScript listing browser with CSS, saved photos, Supabase sign-in, seller photo listing/editing, private buyer/seller messages, and a Price estimate screen using the same trained artifact as `dashboard/`; [`server/`](../server/) has FastAPI and PostgreSQL for the 51 accepted records, plus server-side Supabase token verification for protected workflows. [`compose.yaml`](../compose.yaml) defines local containers. PostgreSQL, API and React were integration-checked using a WSL Docker Engine and local development servers. The price estimate remains experimental and client-side; no governed inference endpoint exists. Tailwind and Recharts have not been added.

The technical requirements and backend schema still describe the **intended larger architecture**. The current prediction runs in browser JavaScript from trained coefficients in `model.json`.

## Model results available for a results section

The current model is **ridge regression on log seller asking price**, using vehicle family and model year. It trains on 40 of the 51 accepted records across seven vehicle families; only families with at least two eligible records are included. The model version is `demo-ridge-log-2026-12-08-v3`.

| Measure | Result | Method |
| --- | ---: | --- |
| Mean absolute error (MAE) | **PHP109,124** | Leave-one-observation-out on 40 rows |
| Root mean squared error (RMSE) | **PHP156,389** | Recomputed on the same 40 leave-one-out predictions on 8 Dec 2026 |
| Cross-validated R² | **0.8634** | `1 − SSE / SST`, using the 40 observed asking prices and their overall mean |
| Median absolute error | PHP68,452 | Same leave-one-out predictions |
| Median-only baseline MAE | PHP326,700 | Median of each training fold |
| Fortuner MAE | PHP173,935 | 15 Fortuner observations in the leave-one-out run |
| Vios MAE | PHP52,915 | 15 Vios observations in the leave-one-out run |

The MAE, median error, baseline, and per-family values are stored in [`dashboard/model.json`](../dashboard/model.json). RMSE and R² above were recomputed from the same data and the `fit`/`predict` functions in the training script; they are not yet stored in the model artifact. The model has **no untouched final test set**, no calibrated prediction interval, and no adjustment for mileage, trim, condition, or location. Reposted vehicles may remain unidentified. R² here mainly describes this small mixed-family snapshot and should not be presented as production accuracy.

**Response-time/performance results:** No repeatable browser load, API latency, or prediction response-time benchmark is recorded. Do not add a response-time figure yet. The new API has listing endpoints but no prediction endpoint.

## Optional PDF export

**Not built.** Mark PDF export as optional and **not implemented** for the current academic demo. The proposal documents describe a future PDF report job and archive, but the running dashboard has no export control or generated report file.

## Timeline and screenshot plates

| Date or period | Verified status |
| --- | --- |
| October 2026 | The supplied proposal PDF is dated October 2026; this is the proposal date, not a verified build milestone. |
| 8 December 2026 | The current 63-record source snapshot, 51-record export, matched local photos, and v3 trained model are recorded. The local dashboard includes browsing, filters, price summaries, prediction, and an in-app car detail view. |
| Future milestones | No committed dates or completed production-stack milestones are evidenced in the repository. Leave dates blank or label them planned. |

**Screenshots:** Four verified React captures exist on the original laptop: `01-react-dashboard.png`, `02-react-fortuner-detail.png`, `03-react-marketplace.png`, and `04-react-prediction.png`. They are omitted from the public repository because the first two show seller listing photos with unverified reuse rights. The proposed report's 12 plates still need a deliberate mapping to actual UI states.

To run the demo for capture: from the project root execute `python -m http.server 8765`, then open [the local dashboard](http://127.0.0.1:8765/dashboard/). The dashboard README gives the same command.
