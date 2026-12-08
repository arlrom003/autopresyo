# API and PostgreSQL starter

This is a local slice of the proposal architecture. It stores the reviewed 51-record asking-price snapshot in PostgreSQL and provides public catalog, listing, car detail, suppressed statistics endpoints, plus seller-owned listings and private buyer/seller messaging. It is not the complete A01–A14 system.

## Local Docker Compose

1. Copy `.env.example` to `.env` in the project root and set a local password.
2. Start a Docker Linux engine (Docker Desktop or WSL).
3. Run `docker compose up --build` from the project root.
4. Open `http://127.0.0.1:8080` for the React interface or `http://127.0.0.1:8000/docs` for the API description.

Compose starts PostgreSQL, runs the idempotent seed job, starts FastAPI, and serves the React build through Nginx. Only localhost ports are published. The static academic demo remains at `dashboard/` and can still run with `python -m http.server 8765`.

This public repository omits the private Facebook export and photos. The seed job creates the schema and exits successfully with zero research listings when `data/facebook/listings-demo.json` is absent. The API returns empty collections and suppressed/null price statistics in that case. The local original dataset can be mounted read-only through Compose; keep it out of Git.

Set `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` in `.env` from Supabase Project Settings → API. The browser receives only the publishable key. The API validates bearer access tokens with Supabase Auth's `/auth/v1/user` endpoint before returning `/api/v1/me`; users without a row in `user_roles` get the `member` role. No privileged role is granted automatically. The app's sign-up form follows the project's email-confirmation setting. Do not put a service-role key in `.env` or the browser build.

New users choose a buyer or seller marketplace profile after Supabase sign-in. Seller accounts can post cars, edit details, choose common Filipino seller tags, replace a photo, and withdraw a listing. The tags are seller claims, not inspection results; “Walang talsik” is a user-proposed option, not an observed research tag. Buyers can filter active seller listings by one tag. Photo uploads accept JPEG, PNG, or WebP up to 5 MB, are resized to at most 1800 px and re-encoded as JPEG without source metadata. Docker stores seller media in the `marketplace_media` volume. Buyer accounts can start a private conversation from an active seller-owned listing; both participants can reply in Messages. The API checks the Supabase token, listing ownership, and conversation membership on each request. The 51 Facebook research listings have no verified seller account and cannot receive in-site messages.

New seller listings also collect mileage, transmission, and fuel type. These remain unknown on older records until the seller edits them. Buyers can filter by those fields. A seller can upload 1–5 photos per car; selecting new photos on edit replaces the gallery. The first photo is the cover. The previous single-photo upload route and existing photos continue to work.

An active seller listing has a public detail endpoint and a descriptive research price-context endpoint. The comparison uses the latest dataset version, same make and first model word, and ±3 model years. It reveals the median and range only for cohorts of at least 10; it always returns the count and snapshot date. Mixed trims, mileage and condition mean the result is an asking-price reference, not a vehicle valuation.

The seed is pinned to `facebook-public-sample-2026-12-08-v6`; a changed source file requires a new version, not silent replacement. The starter migration is `server/schema.sql`. It deliberately stores just the reviewed public projection for this slice, not the future private import/audit/model tables in `backend-schema.md`.

`ALLOW_LOCAL_MEDIA=1` permits the API to serve the matched local photos for this laptop demonstration. Leave it unset for a public deployment until reuse rights and private storage rules are settled. The API never returns a filesystem path as a media URL.

## Verification and limits

Run `.venv\Scripts\python.exe -m unittest server.test_main -v` on Windows after installing `server/requirements.txt` into `.venv`. For the PostgreSQL integration check, set `DATABASE_URL` and `PGPASSWORD` then run `.venv\Scripts\python.exe -m unittest server.test_marketplace_integration -v`. The React build runs with `cd web` then `npm run build`. `docker compose --env-file .env.example config --quiet` validates Compose. The local integration check passed for seller listing creation, photo validation/display, detail editing, withdrawal, buyer contact, seller reply, and denial to a third account; it cleans up its test data. The browser check passed for the marketplace, account-type UI, and trained prediction screen. The live two-account flow also passed on 8 December 2026: one Buyer and one Seller profile, one active photo listing, and one message from each role were observed. The public photo endpoint returned JPEG bytes. No passwords or private message text were inspected.

The current starter has identity verification but no admin mutations, import jobs, prediction endpoint, historical trends, PDF reports, or deployment HTTPS. Do not expose it beyond localhost. The existing `dashboard/` prediction remains the experimental academic candidate until the governed model service is implemented.
