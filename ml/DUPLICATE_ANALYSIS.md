# Duplicate Record Analysis & Preprocessing Decision

**Owner:** Ananya (AIML module)
**Script that produced this analysis:** `ml/eda.py` — run with `python -m ml.eda`

## The question

`heart.csv` has 1025 rows but only 302 are unique (723 "duplicates"). Before
touching this, we investigated *what kind* of duplication this is, since
blindly dropping or blindly keeping rows can both be wrong depending on the
cause.

## What we found

Grouping the dataset by every column's values (not just checking pairs) shows:

| Repeat count | Number of distinct patient records |
|---|---|
| 3x | 187 |
| 4x | 114 |
| 8x | 1 |

**Zero** records appear only once. Every one of the 302 distinct records is
repeated at least 3 times. That pattern — no singletons, everything repeated
in whole-number multiples — is not what you'd expect from real-world data
entry duplication (which tends to produce a mix of unique and occasionally
duplicated rows). It's the signature of a dataset assembled by **concatenating
copies of a smaller base dataset**.

This lines up with the project's reference IEEE paper, which uses a Cleveland
Heart Disease dataset subset of **303 instances** — one row off from our 302
unique records, consistent with `heart.csv` being a repeated/inflated version
of essentially that same base dataset.

We also checked whether the duplication is class-biased (i.e. whether
disease-positive patients were duplicated more than negative ones, which would
distort the class balance if handled carelessly):

- Class balance in the raw 1025 rows: 51.3% positive / 48.7% negative
- Class balance in the 302 unique rows: 54.3% positive / 45.7% negative
- Average repeat count: 3.62x for target=0, 3.21x for target=1

The shift is small — deduplication does not introduce a meaningful class
imbalance problem.

## Why this matters: data leakage

If we split the raw 1025 rows into train/validation/test **before**
deduplicating, an identical copy of the same patient record could land in
both the training set and the test set. The model would then be evaluated
partly on data it has already seen byte-for-byte during training — it isn't
being tested on its ability to generalize to a new patient, just on its
ability to recall a row it memorized. That produces test accuracy numbers
that look good on paper but do not reflect real-world performance, which is
exactly the kind of result our professor's training/validation/testing
requirement is meant to prevent.

## Decision

**We deduplicate to the 302 unique records *before* doing any splitting,
preprocessing, or training.** All of Ananya's ML pipeline (`split_data.py`,
`preprocessing.py`, `train_model.py`, `evaluate_model.py`) operates on this
302-row deduplicated dataset, not the raw 1025.

Trade-off we're accepting: a smaller dataset (302 rows instead of 1025) means
less data to train and evaluate on, and our test set will be small in
absolute terms. We consider this an acceptable, honest trade-off — a smaller
but leakage-free evaluation is more trustworthy than a larger but
contaminated one, and this is the trade-off worth explaining to the professor
if asked.

## What to tell your professor if asked

> "We found that heart.csv isn't 1025 independent patients — it's the same
> 302 unique patient records, each duplicated between 3 and 8 times, with no
> record appearing only once. We verified this by grouping on every column
> rather than just checking pairwise duplicates. Because a random split of
> the raw file could put identical copies of the same patient in both
> training and test data, we deduplicated to the 302 unique records first,
> and did all our splitting and modeling on that leakage-free set."
