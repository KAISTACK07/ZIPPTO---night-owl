# Assumptions

- Naive `legacy_pos` timestamps represent UTC; naive `app` timestamps represent IST. Explicit timestamp offsets take precedence.
- Refund events are negative GMV rows whose IDs end in `-R`; their parent ID is the same ID without that suffix.
- Refund GMV is linked to its delivered parent for refund reporting. It is not subtracted from the supplied contribution-margin formula.
- Enabled store-night calendar ends at the last observed delivered order date in this dataset.
- Local order hour determines rider cost; order-level packaging is applied to each delivered order.
- The store dimension supplies canonical city names. Alias rules are limited to observed aliases and known equivalents in the supplied dataset.
- Experiment assignment is treated as randomized at customer level. No user-level exclusions are made from the assigned denominator.
