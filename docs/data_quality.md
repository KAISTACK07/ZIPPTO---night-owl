# Data quality and reconciliation

The raw inputs remain unchanged under `data/`. The pipeline records duplicate and event counts in `outputs/cleaning_audit.json` and `outputs/cleaning_reconciliation.csv`.

Canonicalization converts UTC/source-system timestamps to Asia/Kolkata, maps city aliases to the cities represented by `stores.csv`, and preserves source fields plus `raw_created_at` and `raw_city`. Exact duplicates are removed first. Logical duplicate IDs are validated across all other event attributes; conflicts stop the pipeline. Events are then deduplicated by ID before test and status treatment. Refund events retain their `-R` event IDs and link to their parent delivered IDs.

Current dataset reconciliation: raw 340,249; after exact deduplication 339,116; after logical deduplication 336,547; test 900; non-test 335,647; cancelled 8,661; refunds 10,005; delivered 316,981. All 10,005 refunds link to a delivered parent. Refund GMV is INR 3,374,553.45. No invalid customer, store, or rider foreign keys were found among delivered events.
