# UI/UX Design Brief

Version 0.2 | Functional brief; brand undecided | 2026-12-08

## Direction

Help users answer: what do similar cars ask for, how does this asking price compare, and how much evidence supports the estimate? Combine clear vehicle browsing with analytical context. Select brand, typography and palette before high-fidelity implementation; no finished identity is implied.

## Screen content

| Screen | Required hierarchy |
| --- | --- |
| Dashboard | Price-check entry, cohort filters, mean/median/range, counts, source/date coverage, monthly trend |
| Records/detail | PHP asking price, specs, locality, source/observation date, disclosures, price-check action |
| Estimate | Vehicle inputs, optional asking price, estimate/interval, target type, model version, data cutoff, support explanation |
| Compare | Up to three cohorts, common constraints, counts and comparable statistics |
| Trends | Monthly values, gaps, counts and price type; explain composition changes are not individual depreciation |
| Factors | Held-out metric units/dates/counts, baseline and importance method; association caveat |
| Reports | Snapshot filters, job state, date, download/expiry |
| Imports/models | Preview errors/counts, explicit commit; candidate metrics/lineage, explicit activation/rollback |

## Filipino disclosures

Support Malamig aircon / Cold aircon, Walang kalampag, Walang blow-by, Walang talsik, Walang usok, Casa-maintained, May service records and Original OR/CR available. Search aliases map to canonical labels. Show “Seller/source reports” above tags. Unknown / Hindi sigurado differs from no issue. Missing imported disclosures stay unknown.

Walang talsik needs context and cannot establish engine health. Show faults beside positive claims. No certification ticks, clean-title guarantees or invented tag premiums. Explain initial predictions exclude these unverified fields.

## Charts, interaction and accessibility

Use PHP axes/units, accessible legends/tooltips and a table alternative. Distinguish observed min/max from a calibrated prediction interval. Display interval level only for documented calibration; explain empirical coverage/limitations. Insufficient data gives coverage guidance and editable inputs, no fabricated estimate.

Stack content on phones; pair context/charts on wider screens. Preserve filter URLs. Use labeled inputs, semantic headings, keyboard navigation, visible focus, adequate contrast and preferred 44px touch targets. Link errors to fields; announce job status without stealing focus. Support zoom/reflow and reduced motion. No hover-only information or color-only chart meaning.

Use original assets and authorized images. Label sample data. Never fabricate accuracy, testimonials or inventory counts. Apply Frontend Design for visual choices and consult Modern Web Guidance during web implementation.
