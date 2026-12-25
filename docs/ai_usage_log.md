# AI usage log

## Cleaning discrepancy and correction

An earlier AI-assisted cleaning implementation removed exact duplicates, then counted test, cancellation, and refund rows before resolving logical duplicate `order_id` values. Its delivered-order count happened to match the independent result, but it retained 10,086 refund events and reported 911 test events and 8,755 cancellations. Independent validation established that 2,569 additional logical duplicates differed only in city spelling and timestamp/source representation.

The implementation now converts timestamps to IST and normalizes city using canonical store cities before duplicate validation. It compares the remaining transactional attributes across duplicate IDs and raises on conflicts, then deduplicates event IDs before status separation. Refund IDs ending in `-R` remain distinct events and are linked to delivered parents after deduplication.

The correction reduces refund GMV from INR 3,399,985.00 after exact-only deduplication to INR 3,374,553.45 after logical deduplication, a reduction of INR 25,431.55. The supplied contribution-margin formula does not subtract refund GMV, so the previously calculated contribution margin was not affected by this refund-row overcount. Refund-adjusted GMV and refund-rate outputs must use the corrected refund events.

A separate AI-assisted economics implementation initially joined each store-date night allocation onto daytime orders on the same date. Inspecting the generated financial comparison exposed the inflated daytime cost. The allocation is now set to zero for non-night orders and a zero-order store-night test protects calendar costs. With the corrected logic, day contribution per order since launch is INR 97.17 and night contribution per order is INR -21.52.

Validation evidence: `python run_pipeline.py` completed with 316,981 delivered events, 10,005 refund events, and no missing refund parents. Regression tests cover canonical logical duplicates, conflicting transactions, refund-parent matching, and the supplied dataset reconciliation. These claims should be updated if subsequent tests or pipeline changes alter results.
