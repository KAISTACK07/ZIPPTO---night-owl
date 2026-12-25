# Methodology

## Cleaning and time

Raw timestamps are localized by source convention (legacy POS naive values are UTC; app naive values are IST) and converted to Asia/Kolkata. Explicit offsets are honored. City aliases map to cities validated from the store dimension. Exact duplicates are removed, then canonical logical duplicates are compared across transaction attributes. Conflicts fail loudly. Event IDs are deduplicated before test/status classification. Refund IDs remain distinct from their parent delivered IDs.

## Economics

Rider cost uses local IST hour. Per-order variable contribution is `0.22 * (GMV - discount) + delivery_fee - rider_cost - packaging_cost`. Fixed cost is INR 2,300 for each enabled store-night after launch, including zero-order nights. Allocated store-night costs are spread across its orders; zero-order costs remain in total contribution reconciliation. Refund-adjusted GMV is reported separately.

## Experiment

The randomized unit is the assigned customer. Means and Welch two-sample tests compare customer outcomes; confidence intervals are based on customer-level outcome variability. Zero-order assigned customers are explicitly retained. This avoids treating repeated orders as independent randomized units. Financial significance is assessed separately from p-values.

## Retention and leakage

Historical features must be computed strictly before a declared observation cutoff. Prediction labels use a separate future window after that cutoff. Feature functions do not include future outcomes.
