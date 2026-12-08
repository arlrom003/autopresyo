# API Document

Version 0.2 | Proposed full contract; public read slice implemented separately in server/ | 2026-12-08

## Implemented local slice

`server/main.py` currently implements `GET /health`, `/catalog`, `/vehicles`, `/vehicles/{id}`, `/vehicles/{id}/photo`, `/statistics`, and `/me` under `/api/v1`. `/me` requires a Supabase bearer access token, verified server-side by Supabase Auth, and returns `{data:{id,roles}}`; the default role is `member`. Public filters currently use make/model names rather than catalog UUIDs. The current response validation/error shape is FastAPI's default, not the proposed uniform error envelope. The photo route works only with `ALLOW_LOCAL_MEDIA=1`. The rest of this document is the proposed contract.

The local marketplace also implements `POST /me/profile` (choose buyer/seller once), `GET/POST /marketplace/listings`, `GET /me/listings`, `POST /marketplace/listings/{id}/contact` (buyer starts thread), `GET /me/conversations`, and `GET/POST /me/conversations/{id}/messages`. All mutations and inbox reads require a validated Supabase bearer token. Seller listing creation requires a seller profile; contact requires a buyer profile; thread reads/replies require buyer or seller membership. The 51 research listings are not contactable inside Auto Presyo.

Marketplace additions: `PUT /marketplace/listings/{id}` replaces seller-owned listing details and sets `active` or `withdrawn`; `POST /marketplace/listings/{id}/photo` accepts one authenticated multipart image; `GET /marketplace/listings/{id}/photo` serves the current resized JPEG for an active listing. The public listing projection includes `has_photo`. A withdrawn listing is absent from public browsing and cannot receive a new contact request. The React price estimate reads a versioned static trained artifact; it is an experimental client calculation, not the proposed governed `/predict-price` service.

Seller tags: `GET /marketplace/tags` returns the curated Filipino options, including the user-proposed “Walang talsik.” `POST /marketplace/listings` and `PUT /marketplace/listings/{id}` accept an optional `tag_ids` array of unique IDs from that list; invalid IDs return 422. Public and seller-owned listing responses include `tag_ids`. `GET /marketplace/listings?tag_id=aircon_cold` filters active listings by one seller claim. Tags describe what a seller reports, not an independent inspection.

Marketplace vehicle details: new seller listings require `mileage_km` (integer, 0–1,000,000), `transmission` (`automatic`, `manual`, `cvt`, `other`), and `fuel_type` (`gasoline`, `diesel`, `hybrid`, `electric`, `other`). Older listings retain null values until edited. Public listing filters accept optional `transmission`, `fuel_type`, and `max_mileage_km` alongside `tag_id`; matching filters are combined with AND.

Photo galleries: `POST /marketplace/listings/{id}/photos` accepts 1–5 multipart fields named `photos`, each a JPEG, PNG, or WebP of at most 5 MB. Uploading replaces the existing gallery; the first image is the cover. The older single `POST /marketplace/listings/{id}/photo` route still works and replaces the gallery with one image. Public and seller-owned listings include `photo_count`; `GET /marketplace/listings/{id}/photo?index=0` through `index=4` serves active listing photos. Existing single-photo listings remain readable as a one-image gallery.

Seller listing detail: `GET /marketplace/listings/{id}` returns the public detail of an active seller listing; withdrawn or unknown IDs return 404. `GET /marketplace/listings/{id}/price-context` compares its asking price with the latest research snapshot using the same make, the first word of the model name as a family, and model years within ±3. It returns the cohort label, year bounds, snapshot date/version, count, and `price_type: "asking"`. Median and range are null when fewer than 10 research listings match. This is descriptive asking-price context, not a transaction-price estimate or trim/mileage/condition-adjusted valuation.

## Conventions

Base /api/v1; UTF-8 JSON; secure provider session cookies with CSRF/origin checks for mutations. Server enforces roles and active account status. Success envelope: {"data": ...}. Collections add meta(page,page_size,has_more), default 20/max 50; stable sort includes ID. ISO UTC timestamps; YYYY-MM-DD calendar dates; integer PHP centavos.

Error envelope: {"error":{"code":"VALIDATION_ERROR","message":"Check fields.","fields":{},"request_id":"..."}}. Status: 400 malformed; 401 sign-in; 403 prohibited; 404 missing/private; 409 stale state/key conflict; 422 validation; 429 throttle with Retry-After; 503 model/service unavailable. No traces or storage keys.

Shared analytics filters: brand_id, model_id, min_year/max_year, min_mileage_km/max_mileage_km, fuel, transmission, location_id, from/to and price_type. Public v1 supports asking only; reject sale analysis until a separate approved dataset exists. Dates filter observation dates. Unknown dates may appear in browsing, never dated analytics. tag_ids combine with AND. Invalid filters fail, never silently broaden.

## Discovery/analytics

| Method/path | Access | Contract |
| --- | --- | --- |
| GET /catalog | Public | Brands/models/localities/enums/tags with aliases/explanations |
| GET /vehicles | Public | Curated latest records; q, shared filters, tag_ids, pagination; sort newest/price_asc/price_desc/mileage_asc; optional photos array |
| GET /vehicles/:id | Public | Specs, asking price, source/date, reported disclosures and optional photos; no raw contacts |
| GET /statistics | Public | Filters, dataset version, as_of, price type, unique count, mean/median/observed min/max or suppressed with null prices |
| POST /comparisons | Public | Read-only; up to three named cohorts plus common constraints; result/counts/coverage per cohort |
| GET /trends | Public | Monthly points with count/suppression; missing periods null |
| GET /model-info | Public | Active ML version, target, supported features/coverage, cutoff, interval method and public evaluation summary |

Records are observations, not guaranteed live inventory. All analysis uses schema aggregation rules and explicit dataset versions.

Photo objects contain an app-controlled media URL, alt text and display order; never return Facebook's signed image URL or a storage key. The local demo resolves the exported `local_photo_path` values. Production media stays private until reuse rights are recorded and approved.

## Prediction/evaluation

| Method/path | Access | Contract |
| --- | --- | --- |
| POST /predict-price | Member | Vehicle inputs plus optional asking price; persist versioned estimated/insufficient_data result |
| GET /me/predictions | Member | Own paginated prediction history |
| GET /analysis/factors | Analyst | ML version, held-out importance method/values, counts and association caveat |
| GET /analysis/model-metrics | Analyst | Dataset/split dates/counts; MAE/RMSE centavos, R-squared, MAPE percent/policy, interval coverage/width and baseline metrics |

Example input (placeholder IDs must be real catalog IDs):

```json
{
  "model_id": "<vehicle model UUID>",
  "year": 2018,
  "mileage_km": 65000,
  "fuel": "gasoline",
  "transmission": "automatic",
  "location_id": "<locality UUID>",
  "asking_price_centavos": 45000000
}
```

model_id identifies the vehicle catalog model; the server resolves brand and active ML artifact. Conditions/tags are not initial prediction features. Estimated output fields: outcome, prediction_id, ml_model_version, dataset_version, target_price_type=asking, data_cutoff, predicted_price_centavos, low_centavos, high_centavos, interval_level=0.90, interval_method, support_level, warnings, optional difference_centavos/difference_percent. Difference = asking minus estimate; percentage = 100*difference/estimate. Do not label a bargain.

insufficient_data returns HTTP 200 with reason_codes, supported coverage and null prices/interval. No healthy active model returns 503. Persist before returning an auditable estimate; persistence failure must not return unlogged success. Apply rate limits and schema-specific support bounds.

## Data administration

| Method/path | Access | Contract |
| --- | --- | --- |
| POST /admin/sources | Admin | Source/type/permission reference; 201 |
| POST /admin/vehicles | Admin | Specs/source identity, price type/value/date/precision; sale requires evidence; 201 |
| PATCH /admin/vehicles/:id | Admin | expected_revision, correction and reason; preserve snapshots |
| POST /admin/imports | Admin | Multipart CSV, source_id/mapping; 202 batch_id/job_id; initial 20 MB/50,000 rows |
| GET /admin/imports/:id | Admin | State, preview_hash, counts and safe errors |
| GET /admin/imports/:id/errors | Admin | Row-error CSV; neutralize spreadsheet formula prefixes |
| POST /admin/imports/:id/commit | Admin | preview_hash and Idempotency-Key; 202; retry returns same job |
| POST /admin/observations/:id/exclude | Admin | expected_revision/reason; exclusion affects future snapshots |

CSV fields: source_record_key, brand, model, year, mileage_km, price_centavos, price_type, fuel, transmission, location. Optional observed_at/date_precision, listed_at, variant, disclosure fields and evidence_reference. Missing dates stay unknown and are excluded from time-based training/trends. Mapping may explicitly convert declared PHP units to centavos; never guess units. Manual/import records share validation.

## Models/reports/jobs

| Method/path | Access | Contract |
| --- | --- | --- |
| POST /admin/models/train | Admin | dataset_version, recipe/config version, idempotency key; 202 job_id |
| GET /admin/models | Admin | Candidate/approved/active/retired models and metrics |
| POST /admin/models/:id/approve | Admin | Expected status, reason and acceptance evidence |
| POST /admin/models/:id/activate | Admin | expected_active_model_id/reason; candidate health-check then atomic switch |
| POST /admin/models/:id/rollback | Admin | Same guard; previously approved compatible artifact only |
| POST /reports | Analyst | Type/filters/dataset_version/optional ML version, idempotency key; 202 report_id/job_id |
| GET /reports | Analyst | Own reports; explicit admin query for audited administration |
| GET /reports/:id | Requester/admin | State, snapshot, dates/expiry |
| GET /reports/:id/download | Requester/admin | Short-lived private link; 409 not ready, 410 expired |
| GET /jobs/:id | Owner/admin | Safe state/progress/result |
| POST /admin/users/:id/roles | Admin | Analyst grant/revoke with reason; protected admin provisioning outside profile edits |

Same idempotency key/payload returns existing run; different payload returns 409. Internal retries are bounded; explicit retry creates a linked new run. Job states/kinds match schema. Scheduler uses internal enqueue functions, not unauthenticated public endpoints. Users cannot upload arbitrary model binaries. Inbox/payments/seller-posting endpoints are deferred.
