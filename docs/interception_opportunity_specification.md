# Supporting analysis: charted interception opportunities, 2023

December 6, 2026. This is a separately labeled play-level supplement to the CB
coverage study. It is not a replication of the CB-level separation–INT-rate
comparison. The assignment model remains unresolved; its final test is unscored.
This supplement does not change responsibility labels or require nearest matching.

## Question and scope

How do FTN's charted interception-worthy throws overlap with actual interceptions
in the defined 2023 regular-season pass universe? Begin with the two-by-two count
table and explicit denominators. Do not infer causal QB fault or CB ability from it.

Use the already collected 2023 PBP/FTN snapshot, across weeks 1–18. Eligibility
matches the previously audited pass universe: REG, pass_attempt=1, sack=0,
qb_spike=0, no_play excluded, exactly one resolved completion/incompletion/INT
outcome. Keep plays without tracking; tracking availability is a separate flag.
This is a defined analytical universe, not a promise that every provider's
published passing-attempt statistic uses the same filter.

The full defined pass universe has 18,248 attempts in 272 games, of which 14,107
are present in the eligible tracking context. Availability must be audited before
interpreting charting. Preserve unknown labels; never replace unknown charting
with false or fill it using the actual interception outcome.

## Measurement and source meaning

The official nflverse FTN dictionary describes `is_interception_worthy` only as
an interception-worthy pass. It does not provide a detailed operational rubric
that identifies causal QB fault or guarantees that charting is independent of
the realized outcome. Preserve the source term rather than renaming it a bad
throw, an easy interception, a QB mistake, or a dropped interception.

Source: [nflreadr FTN data dictionary](https://nflreadr.nflverse.com/articles/dictionary_ftn_charting.html),
checked December 6, 2026. Attribute charting to **FTN Data via nflverse**. The same
file contains catchable-ball, drop and throwaway assessments; those are separate
labels, not interchangeable evidence about why an interception happened.

These are retrospective charting judgments. They cannot enter a purported
pre-throw prediction as though they were known before the pass. Actual INT means
a PBP interception by any defender, not necessarily a CB and not an assigned-CB
target outcome. A worthy throw without an INT is not automatically a dropped pick.

## First descriptive quantities

Report the complete two-by-two counts, missingness, and:

1. Actual INTs / all eligible attempts.
2. Charted-worthy throws / attempts with known charting.
3. Actual INTs among worthy throws / charted-worthy throws: P(INT | worthy).
4. Worthy actual INTs / actual INTs with known charting: P(worthy | INT).
5. Actual INTs among not-worthy throws / charted-not-worthy throws.

The third and fourth quantities have the same overlap numerator but different
denominators. They answer different questions. Do not interpret them as a causal
decomposition of interceptions into QB mistakes, CB skill and luck.

This is a descriptive starting point, not a declaration of a newly held-out
confirmatory test. Availability and an initial cross-tab were inspected during
preparation. No feature, threshold or model was chosen to generate an INT result.
Any later uncertainty calculation should account for clustering by game. No new
significance claim or independent predictive validation is created by this phase.

## Descriptive passer uncertainty step

After inspecting the passer count/rate tables, quantify their conditional
uncertainty using 1,000 Bayesian-bootstrap draws with positive Dirichlet(1)
weights over the 272 observed games, seed 42. All attempts in one game receive
the same weight; the same draw weights apply to all passers and all three rates.
This retains within-game clustering rather than independently resampling throws.

Keep the previously used cohort of passers with at least 100 known-charting
attempts, selected once from the original counts. It is a display/comparison
cohort, not an official qualification rule or a precision guarantee. Do not
reselect the cohort in each weighted draw. Preserve passers with smaller counts
in the input table; do not use their omission to change the pooled reference.

For each passer report worthy throws per 100 known-charting attempts, actual INTs
per 100 known-charting attempts, and worthy INTs per 100 worthy throws. Save the
2.5th/97.5th draw percentiles, counts, number of games with attempts and with worthy
throws, and the largest single-game share of that passer's worthy throws. Also
retain the all-passer pooled rates using the same observed games and draw weights.

These are conditional Bayesian-bootstrap 95% bands for descriptive weighted
observed-game rates. They are not binomial confidence intervals, predictive bands
for a future season, proof of true player differences, or a causal luck/skill
decomposition. Positive weights avoid dropping a sparse passer entirely; they do
not manufacture unobserved games, event types or independent charting evidence.
A rate supported by one worthy-event game can have no within-support bootstrap
variation. Counts and game support must accompany its band. No multiple-player
significance ranking or calibrated season-ahead expected-INT model is selected.

## Relation to the main study

The primary 2022 assigned-CB analysis remains the coverage comparison. The 2023
supplement expands directly observable throw/outcome context over a full regular-
season window. It does not establish that a CB is good, quantify individual
interception opportunities, restore missing assigned-CB target denominators, or
prove that the best CBs are avoided. The original research remains in progress.
