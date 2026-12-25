# AI usage log

## Cleaning discrepancy and correction

An earlier AI-assisted cleaning implementation removed exact duplicates, then counted test, cancellation, and refund rows before resolving logical duplicate `order_id` values. Its delivered-order count happened to match the independent result, but it retained 10,086 refund events and reported 911 test events and 8,755 cancellations. Independent validation established that 2,569 additional logical duplicates differed only in city spelling and timestamp/source representation.

The implementation now converts timestamps to IST and normalizes city using canonical store cities before duplicate validation. It compares the remaining transactional attributes across duplicate IDs and raises on conflicts, then deduplicates event IDs before status separation. Refund IDs ending in `-R` remain distinct events and are linked to delivered parents after deduplication.

The correction reduces refund GMV from INR 3,399,985.00 after exact-only deduplication to INR 3,374,553.45 after logical deduplication, a reduction of INR 25,431.55. The supplied contribution-margin formula does not subtract refund GMV, so the previously calculated contribution margin was not affected by this refund-row overcount. Refund-adjusted GMV and refund-rate outputs must use the corrected refund events.

A separate AI-assisted economics implementation initially joined each store-date night allocation onto daytime orders on the same date. Inspecting the generated financial comparison exposed the inflated daytime cost. The allocation is now set to zero for non-night orders and a zero-order store-night test protects calendar costs. With the corrected logic, day contribution per order since launch is INR 97.17 and night contribution per order is INR -21.52.

The statistical robustness extension also encountered an empty-cancellation edge case in a synthetic balance fixture. The implementation assumed a timestamp column existed after filtering cancellation events; the empty set had no inferred datetime dtype. The path now handles empty cancellation inputs explicitly, with a regression fixture covering zero-history customers. The full test suite is rerun after integration.

Validation evidence: `python run_pipeline.py` completed with 316,981 delivered events, 10,005 refund events, and no missing refund parents. Regression tests cover canonical logical duplicates, conflicting transactions, refund-parent matching, and the supplied dataset reconciliation. These claims should be updated if subsequent tests or pipeline changes alter results.

## Dashboard integration

The Streamlit/Plotly dashboard reads generated aggregate CSV and JSON outputs only. It does not load customer-grain exports or SQLite. Experiment views preserve assigned-customer ITT as primary and label CUPED and city heterogeneity as secondary/exploratory. Store and city break-even views are labeled descriptive; independent-input financial sensitivity is labeled hypothetical and explicitly excludes demand elasticity. The dashboard presents existing pipeline outputs without recomputing analytical definitions.

## Phase 5 — interactive profitability simulator

ChatGPT implemented the aggregate-only scenario model, city baseline export, controls, chart views and automated reconciliation tests. It used the existing financial sensitivity model as an independent check. The original raw data was kept local and unchanged. Hypothetical results use stated assumptions and do not predict demand.

## Dashboard review after Phase 5

ChatGPT checked the dashboard in Chromium, reorganized the overview around city break-even gaps and contribution per night order, and moved overview metrics off the simulator. Experiment intervals now show absolute effects per assigned customer separately from relative lift. Browser checks covered all six tabs on desktop, two mobile views, and the simulator’s volume, reset and city controls. The analytical pipeline and scenario formulas were unchanged.

## Phase 6 — offline repeat-order evaluation

ChatGPT defined a forward 14-day return outcome, implemented time-based validation, baseline comparisons, paired bootstrap and exact linear SHAP calculations. The evaluation report records weak holdout discrimination. No model was deployed or customer scores exported.

## Phase 7 — Ask Night Owl and Responsible AI

The optional OpenAI integration selects approved topic names. Python supplies all answer text, values and sources from aggregate reports. The local matcher is the default. Automated checks use simulated provider responses, including timeouts and unknown topics. They do not measure a live model's routing accuracy. Input screening is partial, so users should leave sensitive information out of questions.

The offline evaluation now groups errors by prior night activity and last settled night-order city. A dashboard error initially read the percentage-point gap before creating that column. The calculation now precedes row selection. The Responsible AI tab displays the corrected gap, approximate confidence intervals and the model's limitations. The reporting minimum and monitoring thresholds are provisional design choices documented in the model card.
