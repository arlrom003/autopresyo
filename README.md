# Auto Presyo

A Philippine used-car asking-price dashboard and local buyer/seller marketplace. The React app uses FastAPI, PostgreSQL, and Supabase Auth. The older academic dashboard remains in `dashboard/`.

## Local setup

1. Copy `.env.example` to `.env`. Set a local PostgreSQL password and your Supabase project URL and **publishable** key. Never use a service-role key in the browser.
2. Start a Docker Linux engine and run `docker compose up --build`.
3. Open <http://127.0.0.1:8080>. Buyers and sellers can sign up from **Buy & sell**. Email confirmation follows the Supabase project's settings.

The public repository contains **no Facebook listing export or saved listing photos**. The reviewed 51-record dataset remains local because photo reuse rights have not been established. To run the research dashboard on the original laptop, keep the private `data/facebook/listings-demo.json` and matching `data/facebook/photos/` directory there; Compose mounts that directory read-only. Without them, the market-data view shows an honest empty state while the buyer/seller marketplace remains usable. Do not commit the private files.

Local screenshots containing seller listing photos are also excluded from Git.

Seller-owned listings and in-site messages live in PostgreSQL. Sellers can upload one JPEG, PNG, or WebP photo (up to 5 MB), edit details, replace the photo, and withdraw a listing. The 51 research listings cannot receive in-site messages because their sellers have no verified Auto Presyo account.

**Price estimate** in the React app uses the same trained academic model as `dashboard/`. It supports only seven observed vehicle families and their year ranges. It is an asking-price experiment with no separate final holdout or calibrated interval.

See [handoff.md](handoff.md) for the current status, [server/README.md](server/README.md) for API checks, and [web/README.md](web/README.md) for frontend development.
