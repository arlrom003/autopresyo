# Auto Presyo local dashboard

The first dashboard release is a static, local-laptop site over the real sample in data/facebook/listings-demo.json. It does not call Facebook or an external API.

## Run it

From the project root, run:

    python -m http.server 8765

Then open http://127.0.0.1:8765/dashboard/ in a browser. Stop the server with Ctrl+C.

## Included

- Overall asking-price count, median, observed range and linked-photo coverage.
- Search over vehicle, location and seller-reported listing details.
- Filters by make and observed Filipino seller tag; sort by asking price or year.
- Filters stay in the URL so the current view can be reloaded or shared.
- Listing cards with local photos, source links, specifications and seller-reported claims/issues.
- An in-app car detail view with the saved photo, full listing details, asking-price evidence, and a link to the source. Each accepted listing currently has one stored photo.
- Summary suppression when fewer than 10 records match.
- A visible note for the Ertiga whose source card displayed PHP350 and whose PHP350,000 scale was recorded at the user's direction.
- An experimental trained asking-price estimate for seven car families and their observed year ranges. Optional listed price shows its difference from the model estimate.

## Train the prediction candidate

From the project root, run:

    python scripts/train_demo_prediction.py

This writes dashboard/model.json. It uses NumPy and 40 real asking-price observations from repeat vehicle families, including 15 Vios and 15 Fortuners. The fixed ridge regression predicts log asking price from vehicle family and year. Leave-one-out mean absolute error is PHP109,124; a median-only baseline has PHP326,700 mean absolute error on the same folds. Fortuner-only leave-one-out MAE is PHP173,935 on 15 observations, compared with PHP304,398 on the earlier four-observation snapshot. These are different validation sets, so the figures describe the two snapshots rather than proving future accuracy. There is no separate final holdout or calibrated range. This model is a classroom candidate, not a production valuation.

The dataset is a small, manually observed snapshot for an academic demo. Prices are asking prices, seller claims are unverified, and the model does not support market-wide conclusions.
