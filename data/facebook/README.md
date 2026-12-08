# Facebook public listing sample

Collected from the two user-supplied public Philippine Facebook groups on December 8, 2026. This is a partial browser-observed snapshot, not a full group scrape or a trained-model dataset.

## Files

| File | Use |
| --- | --- |
| `source-records.json` | Manually reviewed source excerpts, links, image paths and field interpretations |
| `listings-demo.json` / `.csv` | 51 records with an asking price, including one user-authorized scale interpretation |
| `listings-all.json` / `.csv` | All 63 observed records, including exclusions and incomplete records |
| `review-queue.json` / `.csv` | 12 records not eligible for price samples: incomplete, unclear price, down-payment-only, or possible duplicate |
| `tag-candidates.json` | Filipino/English searchable seller-claim aliases with evidence and caveats |
| `manifest.json` | Counts, provenance hash, limitations and collection blocker |
| `photos/` | 51 locally stored images linked to their matching observed records |

Run `python scripts/export_facebook_data.py` from the project root to reproduce the exports. The script exports already observed data; it does not contact Facebook or scrape new posts.

## Collection and review

The two sources are `PANGASINAN USED CAR SALE` (35 records) and `Pampanga Car Buy & Sell` (28 records). Records were manually collected from visible public group feeds and focused searches using the user's signed-in browser session. No groups were joined, private endpoints used, or contact details harvested. This remains a partial snapshot; some feed entries did not expose a record-specific post permalink.

The sample has 51 accepted asking-price observations, 10 records needing review, one down-payment-only exclusion, and one possible duplicate exclusion. Eleven new Fortuner records have full prices and matching photos. Four ads were marked sold at observation; they retain historical asking prices, not confirmed sale prices. Asking prices range from PHP135,000 to PHP21,800,000; the McLaren is a high-price outlier and should not be treated as representative of ordinary cars. The Ertiga commerce card displays `PHP350`; at the user’s direction it is recorded as PHP350,000. The source card does not make the scale explicit, so the original display is preserved and the row is flagged as a user-authorized scale interpretation.

Prices are seller asking prices, not completed sales or independently verified valuations. Down payments are kept separate from full asking prices. The Vios and Fortuner families each have 15 accepted observations, but trim, condition and location coverage are sparse. The experimental trained model is limited to a classroom demonstration; market-wide predictions and historical trends remain unsupported.

## Photos, tags and limits

Fifty-one matching listing photos are saved under `photos/` and referenced by relative `local_photo_path` fields. All 51 accepted price samples have a local photo. These images came from visible listing/photo views. Keep the assets local: reuse rights have not been established.

Filipino tags are searchable seller disclosures, not inspection results. Observed vocabulary includes cold aircon, no blow-by, no overheating, no kalampag, no rust, no collision, complete papers, good tires, underchassis condition, and long-drive-tested claims. The tag candidate file records aliases and evidence. “Walang talsik” remains user-proposed but unobserved. Generic “good aircon” is separate from a cold-aircon claim. Do not treat any seller claim as verified condition.

Mileage, fuel, year, location and price remain null when not evidenced. Approximate mileage is not normalized to an exact number. Public visibility does not establish an open-data license; source reuse terms and any further collection permissions remain unverified. Keep the sample local and exploratory.

## Continue collection

For any later expansion, continue bounded manual review of visible public listings, exclude DP/financing-only prices, check likely duplicates, avoid personal information, and rerun the exporter. The exporter itself performs no network collection.
