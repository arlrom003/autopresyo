# Deploy Auto Presyo on Vercel Hobby

The repository is configured as one Vercel project: Vite serves the React site and a Python Function serves the existing FastAPI routes at `/api/v1/*`. Use the repository root as the Vercel project root. The public site and API share one origin, so no CORS setting is needed.

## Prepare Supabase

1. Use the same Supabase project for Auth and PostgreSQL. In **SQL Editor**, run [`server/schema.sql`](../server/schema.sql) once. The migration enables row-level security on all app tables; the browser never reads those tables directly.
2. In **Connect**, copy the **Transaction pooler** PostgreSQL URI. Use its database password, and append `?sslmode=require` if the URI does not already specify SSL. Keep the URI private. Vercel uses this URI as `DATABASE_URL`; the API disables prepared statements for the transaction pooler.
3. In **Authentication → URL Configuration**, add the final `https://<project>.vercel.app` URL as the Site URL and an allowed redirect URL. Email confirmation behavior follows the Supabase Auth settings.

## Configure Vercel

1. On Vercel Hobby, import `arlrom003/autopresyo` from GitHub. Set **Root Directory** to the repository root. The checked-in `vercel.json` supplies install/build/output and API routing settings.
2. Add these environment variables for **Production** and **Preview**:

   | Name | Value |
   | --- | --- |
   | `DATABASE_URL` | Supabase Transaction pooler URI with SSL; server only |
   | `SUPABASE_URL` | Existing Supabase project URL; server token verification |
   | `SUPABASE_PUBLISHABLE_KEY` | Existing publishable key; server token verification |
   | `VITE_SUPABASE_URL` | Same project URL; public browser build |
   | `VITE_SUPABASE_PUBLISHABLE_KEY` | Same publishable key; public browser build |

3. Deploy. Open `/api/v1/health`; it must return `{"data":{"status":"ok"}}`. Then open the site, create buyer and seller profiles, post a photo listing, send a buyer message, and reply as seller. Do not place a database password or a Supabase secret/service-role key in a `VITE_` variable.

## Data and limits

The public repository intentionally excludes the private Facebook research export and its photos. On 9 December 2026, the 51 reviewed records were imported into Supabase and their 51 matched photos were uploaded to the private `research-photos` bucket. [`server/research_photo_policy.sql`](../server/research_photo_policy.sql) is applied, allowing signed-in users to request one-hour photo URLs. The live dashboard shows the imported records and prompts signed-out visitors to sign in for photos. A signed-in browser photo check is still pending. Signed URLs can be shared during their lifetime. Local marketplace profiles, messages, and uploaded photos stay local until deliberately migrated. New online seller photos are resized in the browser, then stored in PostgreSQL so Vercel's temporary filesystem does not lose them.

Vercel Hobby is free for personal, non-commercial use, including this academic demonstration. Supabase Free currently includes a 500 MB database and can pause after low activity. Five optimized photos per listing fit the Vercel Function's 4.5 MB request limit, but the database storage limit makes this setup suitable for a small demo, not a growing public marketplace. Review pricing and data/photo rights before broader use.

Sources: [Vercel Hobby](https://vercel.com/docs/plans/hobby), [Vercel Python Functions](https://vercel.com/docs/functions/runtimes/python), [Vercel Function payload limit](https://vercel.com/docs/functions/limitations), [Supabase transaction pooler](https://supabase.com/docs/guides/database/connecting-to-postgres), [Supabase Free database](https://supabase.com/kb/faqs/platform/database-only-cost).
