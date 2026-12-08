# Backend Schema

Version 0.2 | Logical full PostgreSQL model; starter public-listing schema in server/schema.sql | 2026-12-08

The implemented schema contains `dataset_versions`, flattened `vehicle_listings`, `user_roles`, plus `marketplace_profiles`, `marketplace_listings`, `marketplace_conversations`, and `marketplace_messages` keyed by Supabase Auth UUID. Seller-owned listings store optional Filipino `tag_ids`, `mileage_km`, `transmission`, and `fuel_type`. New posts require the three vehicle details; legacy rows may be null. `photo_files` stores up to five ordered file references, while `photo_file` remains for existing one-photo listings. Seller photo bytes live outside PostgreSQL in a local directory or Docker volume. The larger table list below is the intended analytical model and has not been migrated.

## Conventions

UUID primary keys unless stated. Timestamps UTC; money bigint PHP centavos; mileage integer >=0; prices >0. Price type asking/sale is mandatory. Mutable records carry revision and timestamps. Default FK deletion is RESTRICT; approved retention jobs purge/anonymize deliberately. Authentication identities come from a selected provider.

## Tables

| Table | Fields/constraints |
| --- | --- |
| profiles | id FK auth identity; display_name; status active/suspended/closed; created_at. Email stays private in auth provider |
| user_roles | user_id FK; role analyst/admin; composite PK; privileged assignment only |
| sources | id; name; type csv/feed/manual; permission_reference; permitted_use; active |
| brands | id; name unique; aliases |
| vehicle_models | id; brand_id FK; name; unique(brand_id,name) |
| locations | id; locality codes/names and dataset provenance |
| vehicles | id; model_id FK; variant nullable; year; mileage_km; fuel; transmission; body_type; location_id FK; identity_group_id; visibility included/excluded; revision |
| source_records | id; source_id FK; external_record_key; vehicle_id FK; listed_at nullable; first_seen_at; last_seen_at; raw_hash; unique(source_id,external_record_key) |
| listing_media | id; source_record_id FK; private_storage_key; media_type; alt_text; captured_at; checksum; display_order; review_state; unique(source_record_id,checksum) |
| import_batches | id; source_id FK; creator_id FK; private_file_key/hash; mapping_json; transform_version; preview_hash; status; received/accepted/rejected/duplicate/flagged/committed/excluded counts; committed_at; commit_job_id nullable FK |
| import_row_results | batch_id FK; row_number; raw_hash; normalized_json private; disposition accepted/rejected/duplicate; outlier_flag; reasons JSONB; PK(batch_id,row_number) |
| price_observations | id; source_record_id FK; batch_id nullable FK; price_centavos; currency PHP; price_type; evidence_reference nullable; observed_at nullable; date_precision day/month/unknown; imported_at; source_observation_key; supersedes_observation_id nullable FK; excluded boolean; exclusion_reason; revision; unique(source_record_id,source_observation_key) |
| vehicle_disclosures | source_record_id PK/FK; answers JSONB; issues_notes; registration_expires_on nullable; provenance seller_reported/source_reported; reported_at nullable |
| tags | id text PK; Filipino/English labels; aliases; explanation; disclosure_key; triggering_value; active |
| dataset_versions | id; version unique; manifest_key/hash; transform_version; cutoff; target_price_type; included/excluded counts; created_at |
| dataset_members | dataset_id FK; observation_id FK; frozen_features JSONB; frozen_target_centavos; split train/calibration/test; identity_group_id; PK(dataset_id,observation_id) |
| cohort_aggregates | id; dataset_id FK; cohort_key; period_start/end nullable; price_type; aggregation_version; unique_vehicle_count; mean/median/min/max_centavos; suppressed; aggregate_key unique |
| ml_models | id; version unique; dataset_id FK; target_price_type; algorithm; artifact_key/hash; feature_schema/support_policy/calibration/metrics JSONB; status training/evaluated/approved/active/retired/rejected; trained_at; approved_by nullable FK |
| price_predictions | id; user_id FK; model_id FK; input_json; optional asking_price_centavos; outcome estimated/insufficient_data; predicted/low/high_centavos nullable; interval_level nullable; reason_codes; request_id; created_at |
| jobs | id; kind validate_import/commit_import/train_model/generate_report; owner_id FK; state queued/running/succeeded/failed/cancelled; idempotency_key unique; payload/result JSONB; lease_until; heartbeat; attempts/max_attempts; safe_error; timestamps |
| archived_reports | id; job_id unique FK; requester_id FK; dataset_id FK; model_id nullable FK; filters_json; report_type; period_start/end; private_storage_key nullable; expires_at; created_at |
| audit_events | id; actor_id nullable FK for scheduler; action; entity_type/id; reason; revision; safe_metadata JSONB; created_at; append-only |

Source identities do not prove cross-source vehicle identity. Deduplication groups defensible matches and flags uncertain ones. Dataset members freeze features/targets; later corrections cannot alter a trained model's lineage. Supersede or exclude observations with audit history rather than overwriting frozen snapshots.

## Constraints and aggregation

Validate year 1900 through current year+1. Sale prices require evidence_reference. Unknown observation dates stay null and are excluded from trends/time-based training. Import arrival cannot create historical observations. accepted/rejected/duplicate preview counts partition received rows; flagged is a subset. Commit excludes unresolved outliers and records final committed/excluded counts.

Exactly one active ML model per target type using a partial unique index; activation is transactional and audited after health check. Prediction bounds satisfy low <= predicted <= high. insufficient_data uses null prices. ML version references dataset target type consistently.

Cross-sectional statistics use latest eligible observation per vehicle within the period. Trends use latest per vehicle/month. Aggregate key combines dataset, cohort, period, price_type and rule version. Public cohorts below initial configurable minimum of 10 unique vehicles suppress price values. Recompute aggregates when a curated dataset changes.

## Filipino tags

Use canonical tag IDs with Filipino display labels and searchable Filipino/English aliases. Search candidates confirmed by this sample include `aircon_cold` (Malamig aircon), `engine_no_blowby` (Walang blow-by), `engine_no_overheating`, `engine_no_smoke` (Walang usok), `suspension_no_rattle` (Walang kalampag), `body_no_rust` (Walang bulok), `body_no_collision` (Walang bangga), no leak, no dents/scratches, complete-papers/OR-CR claims, and seller-use claims such as lady-driven/personal-use. The sample also shows why generic “good aircon” must not be promoted to “cold aircon.” User-proposed `oil_splatter_absent` (Walang talsik) remains a candidate until observed or explicitly entered by a seller. Keep each tag as seller-reported, dated and source-linked; never present it as inspected or verified. Missing answers become unknown. Exclude these fields from initial ML features. See `data/facebook/tag-candidates.json` for aliases, evidence and caveats.

## Access/indexes

Public reads curated vehicle projections and suppression-safe aggregates/catalogs. Members access own predictions. Analysts access evaluation and own reports, not raw private source data. Admins manage imports/models/users; workers use narrow credentials. Object storage permissions are independent of API checks. No browser database/service secrets.

Index vehicle model/location/year/mileage; observations(source_record_id,observed_at) and (price_type,observed_at); source keys; jobs(state,lease_until); predictions(user_id,created_at); reports(requester_id,created_at). Add JSONB indexes only for measured queries. Raw files, manifests, model binaries and PDFs stay private. Marketplace postings/inbox/saved tables are deferred.
