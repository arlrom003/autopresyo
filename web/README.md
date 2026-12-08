# React frontend starter

The React/TypeScript app consumes the FastAPI endpoints. It has a market-data dashboard with reviewed photos and Filipino tag filters, a **Price estimate** screen using the trained academic model, and a separate Buy & sell area. Supabase email/password accounts choose buyer or seller; sellers post/edit cars with a photo and optional Filipino seller tags, buyers filter those tags and contact a seller, and both read/reply in a private inbox. The tags are seller claims, not inspection results. The 51 research listings are separate from seller-owned listings because their posters have not joined Auto Presyo.

The seller form now requires mileage, transmission, and fuel type and accepts up to five photos. On edit, selecting photos replaces the gallery; leaving the file field empty keeps existing photos. Browse cards show the details, include photo controls, and offer filters for tag, transmission, fuel type, and maximum mileage. Older listings show missing details as “Not provided” until sellers update them.

Each active seller listing opens a shareable `?listing=<id>` detail view. It shows the full gallery, specifications, seller claims, contact action, an optional personal buyer checklist, and the local research asking-price median/range when at least 10 same-family records within ±3 years match. Counts and caveats stay visible; the checklist boxes are temporary reminders, not verification flags.

For a local development server, run `npm install` and `npm run dev` in this directory after the API is running. Vite proxies `/api` to `127.0.0.1:8000`. Copy the project URL and publishable key to `web/.env.local` as `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY`. For the combined stack use `docker compose up --build` from the project root and open `http://127.0.0.1:8080`. Compose passes the publishable values at build time. The account UI shows roles only after the backend verifies the access token.

The full proposal's admin, analyst, prediction, trend and report screens have not yet been migrated into this app.
