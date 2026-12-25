# Methodology

## Cleaning and time

Raw timestamps are localized by source convention (legacy POS naive values are UTC; app naive values are IST) and converted to Asia/Kolkata. Explicit offsets are honored. City aliases map to cities validated from the store dimension. Exact duplicates are removed, then canonical logical duplicates are compared across transaction attributes. Conflicts fail loudly. Event IDs are deduplicated before test/status classification. Refund IDs remain distinct from their parent delivered IDs.

## Economics

Rider cost uses local IST hour. Per-order variable contribution is `0.22 * (GMV - discount) + delivery_fee - rider_cost - packaging_cost`. Fixed cost is INR 2,300 for each enabled store-night after launch, including zero-order nights. Allocated store-night costs are spread across its orders; zero-order costs remain in total contribution reconciliation. Refund-adjusted GMV is reported separately.

## Experiment

The randomized unit is the assigned customer. Welch two-sample tests compare customer outcomes; percentile bootstrap intervals resample customers within arm with seed 2026 and 2,000 replicates. Zero-order assigned customers remain in every assigned-user denominator. Pre-treatment balance includes order count and GMV standardized mean differences; sample ratio is checked against equal allocation. Weekly effects use all assigned customers as denominator. The novelty comparison defines early as the first two observed ISO weeks and later as remaining weeks, then bootstraps the customer-level early-minus-later treatment-effect interaction. P-values and intervals are evidence about statistical uncertainty; variable contribution effects and total observed-arm estimates are separate financial measures. Common fixed store-night cost is not treated as incremental treatment cost.

Expanded pre-treatment balance derives historical order count, GMV, AOV, night-order count, recency, tenure, refund events/GMV, cancellation count, and one-hot city indicators strictly before launch. Continuous and binary-indicator SMDs use pooled standard deviation; absolute values above 0.10 are flagged. Zero historical orders and amounts are zero; AOV for non-purchasers is set to zero and recency remains missing. Missing counts are reported per arm. Assignment integrity verifies unique assignment IDs, group conflicts, customer coverage, and date alignment.

Novelty sensitivity uses the observed 56-day experiment. For 3, 7, and 14 days, it compares adjacent equal-length early and later windows; an additional equal-half 28-day comparison is produced. Counts are normalized per assigned customer per exposure day. Customer bootstrap resampling preserves repeated outcomes within each customer. Windows overlap and tests are exploratory, unadjusted for multiple comparisons. The current novelty result is not evidence of no novelty effect.

CUPED is a sensitivity check using historical order count as the pre-treatment covariate. The primary ITT remains unadjusted. City heterogeneity results are exploratory and not multiplicity-adjusted.

SQL answers are recomputed independently in Pandas. The pipeline writes one reconciliation row per question with both results, maximum numeric difference, tolerance, and pass/fail status, and raises if any question fails.

## Retention and leakage

Historical features must be computed strictly before a declared observation cutoff. Prediction labels use a separate future window beginning at the cutoff and ending exclusively at cutoff plus horizon. Feature functions do not include future outcomes. Customer-level feature/label exports are ignored by Git and remain local; aggregate cohort retention is safe for dashboard use.

## Financial sensitivity

Scenario outputs vary order volume, AOV, rider cost, and fixed store cost independently. The AOV factor scales gross GMV and discounts proportionately; order volume scales order-level fees and costs; rider-cost and fixed-cost factors alter those cost totals. No demand elasticity or interaction between scenario inputs is assumed. Scenario rows are hypothetical, not causal or forecast estimates. Break-even uses observed variable contribution per order and fixed cost; non-positive unit contribution has no finite break-even volume.

## Phase 5 interactive scenario model

The city baseline includes observed night orders, gross GMV, discounts, signed refund GMV, goods revenue (net revenue less delivery fees), delivery fees, rider costs, packaging costs and expected fixed night-store costs. Network baselines sum these components before deriving per-order metrics.

With multipliers V (volume), A (AOV), R (rider cost) and F (fixed cost):
- Orders = observed orders × V.
- Gross GMV, discounts, refund GMV and goods revenue = observed amount × V × A.
- Net GMV = gross GMV + signed refunds.
- Delivery fees and packaging = observed amount × V.
- Rider cost = observed cost × V × R, fixed cost = observed cost × F.
- Variable contribution = goods revenue + fees − rider cost − packaging.
- Total contribution = variable contribution − fixed cost.
- Break-even volume = fixed cost / variable contribution per order, rounded up for whole-order requirements. Non-positive unit margins cannot cover positive fixed costs. Zero observed volume leaves unknown unit economics. Zero scenario volume still incurs fixed operating costs and has undefined net contribution per order.

Unit economics are derived at the chosen input settings even if scenario volume is zero. Single-lever thresholds hold other inputs constant and express changes relative to the current scenario inputs. Network break-even assumes observed city mix. The saved 108-row grid is retained as independent reconciliation evidence. No demand elasticity, intervention impact or forecast is inferred.
