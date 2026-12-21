**Holdout v3 and oracle approved by gpt-6.1-sol with xhigh reasoning.**

The independent reviewer checked 38 cases, including 26 standalone cases and six two-turn chains, with 37 answer/partial cases. The questions match the date roles, periods, geography roles, metric formulas and declared precision. All 37 oracle queries execute and pass type validation on the pinned read-only warehouse.

The reviewer found a tied cutoff in chain 6. The question now explicitly requests A–Z mode-name order for equal rates. The period, tied data and oracle SQL were retained. The initial dataset is preserved in `pre-review-holdout-v3.json`.

The approved dataset SHA-256 is `042fb2b208ae2f6b434f1cf0e73b214ba6371517501bf53fe03b8cbc8b716100`. Retired cases match v2. All 537 locked runtime files and warehouse bytes remained unchanged during dataset review. No live model API calls were used for this review.
