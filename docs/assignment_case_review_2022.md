# Validation assignment case review: seven primary disagreements

This packet contains **all seven** primary disagreements in the 17 retained Man/10+ validation cases (weeks 5–6), spanning six unique plays. It is an error-diagnosis subset, not an estimate of error prevalence or a newly corrected training sample. The ten primary agreements remain in the complete case-review CSV.

Each plot uses all available frames from the verified snap through one frame before `pass_forward`, rather than only the four snapshots supplied to the model. Circles mark the snap and crosses the final pre-throw point. The right panel measures the CB's distance to each of the two receivers at each synchronized frame. No post-throw tracking or INT outcomes are used here.

**Read the labels literally:** orange is the recorded primary; blue is the model proposal. Neither color identifies independently verified responsibility. Geometry can flag a plausible mismatch or overlap, but cannot establish the play call, an intended switch or a blown assignment. No film has been reviewed, no source labels have been changed, and final-test weeks 7–9 remain unscored.

## What the Bassey example establishes

The stored primary receiver is Jelani Woods; the model proposes Parris Campbell. Bassey's pre-throw path stays near Campbell's while Woods moves away laterally. Their final distances are 2.047 and 31.790 yards, respectively. The source assigns Woods as primary to both Bassey and K'Waun Williams on this play. Multiple assignments are not automatically wrong; this combination merits independent review.

This is therefore a source-label disagreement with a plausible movement alternative, **not a confirmed 29.743-yard correction**. If the label is valid, the model hides large primary separation. If the label is inaccurate or reflects responsibility not captured by the plotted movement, treating it as unquestioned truth misstates model performance. Tracking alone does not decide between these explanations.

The Roby proposal matches his recorded secondary receiver. That explains one form of disagreement, but secondary agreement still does not preserve recorded-primary separation. Six other cases disagree with both recorded labels. Two of these records come from the same play; avoid treating them as independent errors.

## Review task

For each case, note whether a recorded secondary explains the identity disagreement, what the paths show, and what additional evidence would be needed to resolve responsibility. Keep unresolved cases unresolved. Do not drop the 10+ group or relabel it just because the model looks plausible. This review does not yet justify a Man-only 2023 replication.

## 1. Essang Bassey — game 2022100600, play 1938

| Recorded primary | Model proposal | Proposal matches recorded secondary? | Top probability | Recorded / proposed distance | Signed difference |
|---|---|---|---:|---:|---:|
| Jelani Woods | Parris Campbell | No | 99.9% | 31.790 / 2.047 yd | -29.743 yd |

![Pre-throw paths and receiver distances for Essang Bassey](../reports/figures/case_review_2022100600_1938_52764.png)

Complete synchronized frames per player: 47. Responsibility remains unresolved by this plot.

## 2. Bradley Roby — game 2022100906, play 413

| Recorded primary | Model proposal | Proposal matches recorded secondary? | Top probability | Recorded / proposed distance | Signed difference |
|---|---|---|---:|---:|---:|
| D'Wayne Eskridge | Tyler Lockett | Yes | 99.9% | 14.881 / 0.440 yd | -14.441 yd |

![Pre-throw paths and receiver distances for Bradley Roby](../reports/figures/case_review_2022100906_413_41257.png)

Complete synchronized frames per player: 46. Responsibility remains unresolved by this plot.

## 3. K'Waun Williams — game 2022100600, play 1938

| Recorded primary | Model proposal | Proposal matches recorded secondary? | Top probability | Recorded / proposed distance | Signed difference |
|---|---|---|---:|---:|---:|
| Jelani Woods | Ashton Dulin | No | 49.8% | 21.212 / 11.588 yd | -9.624 yd |

![Pre-throw paths and receiver distances for K'Waun Williams](../reports/figures/case_review_2022100600_1938_42030.png)

Complete synchronized frames per player: 47. Responsibility remains unresolved by this plot.

## 4. Eli Apple — game 2022101605, play 3186

| Recorded primary | Model proposal | Proposal matches recorded secondary? | Top probability | Recorded / proposed distance | Signed difference |
|---|---|---|---:|---:|---:|
| J.P. Holtz | Alvin Kamara | No | 68.1% | 11.104 / 1.668 yd | -9.436 yd |

![Pre-throw paths and receiver distances for Eli Apple](../reports/figures/case_review_2022101605_3186_43299.png)

Complete synchronized frames per player: 36. Responsibility remains unresolved by this plot.

## 5. Myles Bryant — game 2022101601, play 2387

| Recorded primary | Model proposal | Proposal matches recorded secondary? | Top probability | Recorded / proposed distance | Signed difference |
|---|---|---|---:|---:|---:|
| David Bell | Kareem Hunt | No | 91.9% | 12.176 / 4.018 yd | -8.158 yd |

![Pre-throw paths and receiver distances for Myles Bryant](../reports/figures/case_review_2022101601_2387_52991.png)

Complete synchronized frames per player: 31. Responsibility remains unresolved by this plot.

## 6. Greg Newsome — game 2022100902, play 2749

| Recorded primary | Model proposal | Proposal matches recorded secondary? | Top probability | Recorded / proposed distance | Signed difference |
|---|---|---|---:|---:|---:|
| Jason Moore | DeAndre Carter | No | 78.6% | 11.131 / 7.145 yd | -3.986 yd |

![Pre-throw paths and receiver distances for Greg Newsome](../reports/figures/case_review_2022100902_2749_53455.png)

Complete synchronized frames per player: 23. Responsibility remains unresolved by this plot.

## 7. Chris Harris — game 2022101605, play 3347

| Recorded primary | Model proposal | Proposal matches recorded secondary? | Top probability | Recorded / proposed distance | Signed difference |
|---|---|---|---:|---:|---:|
| Tyler Boyd | Samaje Perine | No | 71.1% | 11.730 / 14.383 yd | +2.653 yd |

![Pre-throw paths and receiver distances for Chris Harris](../reports/figures/case_review_2022101605_3347_37724.png)

Complete synchronized frames per player: 78. Responsibility remains unresolved by this plot.

## Reproduction

Run `uv run --locked python scripts/prepare_assignment_case_review.py` to regenerate the case list. Then run `uv run --locked python scripts/plot_assignment_review_case.py --review-row N` for rows 0 through 6. Raw extracts, distance CSVs and metadata are in `data/staging/assignment_movement_2022/`; PNG/SVG plots are in `reports/figures/`. Raw source validity here records file size and modification time, not a fresh full-file hash.
