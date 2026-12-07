# 2024 same-method replication: analytical checkpoint

Gavin ran notebook 08 and supplied the main three comparisons, all fixed target
thresholds and the single early-depth partial correlation. The uncertainty
preparation reproduces his point estimates without changing the cohort or inputs.
This completes the planned numerical checkpoint; the broader coverage thesis
remains open. These are analytical interpretations, not article copy.

## What was compared

The original 60-CB cohort has at least 20 source targets and five represented
games in each period. Early means weeks 1–9; late means weeks 10–18. Counts are
summed before computing rates, combining teams for a player who moved. Each CB
has equal weight in the correlation. There are 2,346 early source targets with
47 recorded INTs and 2,140 late targets with 48 INTs. Thirty-two CBs have an early
INT and thirty have a late INT; sparse events remain a limitation.

Source completion percentage allowed is an imperfect coverage-outcome proxy.
Recorded INTs per 100 source targets are density, not a verified probability on
one completely partitioned assigned-target set. The source warnings and
[comparison-scope audit](coverage_replication_2024_preparation.md) are retained.
Three unresolved out-of-scope exposure records still block the unrestricted
season build; they did not change any planned eligibility set or included counts.

## Fixed-cohort uncertainty

The same procedure as 2025 uses 1,000 positive Dirichlet(1) game-weight draws,
seed 42, independently within early and late periods. Game weights are shared
across CBs and statistics. The original cohort remains fixed. All 267 observed
candidate games are represented in the scoped input, with 138 early and 129 late
games. These are not all 272 upstream games; source coverage remains incomplete.

For the depth sensitivity, target-weighted early aDOT and both linear projections
are recomputed in every draw. The unadjusted draws match exactly between the main
and sensitivity calculations. Each reported statistic has 1,000 valid draws and
zero undefined draws. Brackets below are conditional 95% Bayesian-bootstrap
bands, not a guarantee of population coverage or a causal interval.

| Comparison | Pearson [95% band] | Spearman [95% band] |
|---|---:|---:|
| Early vs late completion percentage | 0.0711 [−0.1710, 0.2446] | 0.0362 [−0.1903, 0.2453] |
| Early completion percentage vs later INT density | −0.1651 [−0.3026, 0.1029] | −0.1133 [−0.2388, 0.0943] |
| Early vs late INT density | 0.1284 [−0.0915, 0.3140] | 0.1713 [0.0630, 0.2915] |

| Same-cohort early-depth sensitivity | Pearson estimate [95% band] |
|---|---:|
| Main unadjusted association | −0.1651 [−0.3026, 0.1029] |
| Partial correlation, controlling early target-weighted aDOT | −0.0322 [−0.2343, 0.1974] |
| Partial minus unadjusted | +0.1329 [−0.0152, 0.1799] |

The weak negative main point association is in the direction expected if lower
completion percentage predicts higher later INT density. Its uncertainty permits
relationships in either direction. The partial point estimate is near zero, but
its band remains broad. The change band also includes zero: do not state that
depth definitively explains the association or quote a causal percentage explained.

Completion percentage has little observed early/late consistency here. That
weakens confidence in using this season's early value as a stable coverage
measure; it does not show CB ability itself is unstable. Measurement noise,
matchup changes and sparse observations can obscure a relationship. No mechanical
attenuation correction or true-skill ranking is justified.

INT persistence is modestly positive by rank, and its Spearman band lies above
zero. Pearson is also positive but its band includes zero. Both are retained;
the result must not be summarized as uniformly zero persistence or as strong,
generalizable predictability. Different statistics summarize different features
of a tied, sparse outcome distribution. No formal comparison of these two
coefficients, or of coverage and INT persistence, is reported.

## Fixed thresholds and influence

| Minimum targets per period | CBs | Main-association Pearson | Main-association Spearman |
|---|---:|---:|---:|
| 10 | 73 | −0.1793 | −0.1422 |
| **20 (main)** | **60** | **−0.1651** | **−0.1133** |
| 30 | 33 | −0.1594 | −0.0424 |

The observed Pearson sign is consistent across the fixed thresholds. These
overlapping samples are sensitivity checks, not three independent replications.
The higher-threshold group's completion-consistency coefficient is more positive;
it does not replace the prespecified main cohort. All three comparisons and both
correlation methods are saved for every threshold.

The planned single-CB omission diagnostic is saved in
`data/processed/cb_coverage_influence_2024.csv`. It omits each CB once without
changing any player's counts or removing an influential observation from the
reported main result. Gavin independently reproduced the full range in notebook
08: **−0.213725 to −0.103913**. Every omission retains the negative sign, so no
single CB is necessary for that sign. The magnitude can still shift, and the
uncertainty band on the original full-sample coefficient still includes zero.
Influence is distinct from uncertainty and measurement validity.

## Alongside 2025

| Same protocol, distinct season cohorts | 2024: 60 CBs | 2025: 63 CBs |
|---|---:|---:|
| Main Pearson [95% band] | −0.1651 [−0.3026, 0.1029] | −0.1980 [−0.3140, 0.0788] |
| Partial Pearson, early depth [95% band] | −0.0322 [−0.2343, 0.1974] | −0.1443 [−0.2926, 0.1442] |
| Completion-consistency Pearson [95% band] | 0.0711 [−0.1710, 0.2446] | 0.4008 [0.0799, 0.4337] |

Both seasons have weak negative unadjusted point associations and relevant
association bands including zero. Depth adjustment attenuates both point estimates,
more visibly in 2024. These similarities do not prove a shared population effect;
neither band proves absence of an effect. The completion-consistency point estimate
is lower in 2024, but no formal between-season difference test has been performed.
Players recur across seasons, so these are separate season windows, not independent
CB populations to pool casually. No causal QB-error, avoidance or luck mechanism
is established by these correlations.

## Completed analyst checkpoint and reproduction

Gavin has loaded the period and depth uncertainty CSVs and independently run the
single-CB omission check. All planned 2024 comparisons, fixed thresholds,
uncertainty and influence diagnostics are now complete and consolidated in the
[shared evidence summary](research_evidence_summary.md). This closes this
replication phase, not the broader thesis. The main unresolved objective is
coverage measurement and validation: weak proxy consistency limits what an
uncertain coverage/INT association can establish about underlying skill.
The existing notebook has not been overwritten. The result-loading cell is:

```python
period_uncertainty = pd.read_csv(PROCESSED / "cb_coverage_period_uncertainty_2024.csv")
depth_uncertainty = pd.read_csv(PROCESSED / "cb_coverage_depth_sensitivity_2024.csv")
display(period_uncertainty.round(4))
display(depth_uncertainty.round(4))
```

To reproduce the saved calculations from the project environment:

```bash
uv run --locked python scripts/coverage_replication_uncertainty_2024.py
```

The command imports the same numerical helpers used for 2025 but writes only
2024 outputs. It verifies preparation hashes, the full observed candidate game
universe, the unchanged cohort and agreement with Gavin's reported estimates.
Source/code/specification hashes and all output hashes are in
`cb_coverage_replication_uncertainty_2024_metadata.json`. Per-draw values, all
threshold sensitivities, the influence diagnostic and original CB event support
are retained. Existing 2024 preparation tables, all notebook files and 2025
data/results remain unchanged. All 48 unit tests pass.
