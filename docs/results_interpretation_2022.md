# Research interpretation: coverage and interception rates

**Scope: targeted-pass pilot.** The original research question remains open. The
[measurement-extension audit and plan](bdb2026_compatibility_audit.md) describe the
next phase; the results below are preserved as the first exploratory study.

Prepared December 6, 2026. This is an internal research note for analysis and
editorial handoff, not article copy. Numerical results come from the saved project
outputs listed below. All findings refer to **2022 weeks 1–9**; the 2025 Big Data
Bowl label identifies the dataset edition, not the NFL season analyzed.

## Overall interpretation

Among 94 eligible cornerbacks, interception rate showed almost no association
with our measure of adjusted receiver separation at quarterback release. Using
recorded primary-or-secondary assignments, the Pearson correlation was −0.003738
and the Spearman correlation was −0.011775. The coverage measure had a modest
negative association with recorded non-interception pass-defense rates, but the
paired uncertainty interval did not clearly distinguish that association from
the broader interception-rate association. The separation score also showed weak
consistency between the early and late periods. These findings describe a lack
of observed alignment between interception rate and this particular coverage
proxy. They do not decisively establish whether interception rate identifies
underlying coverage ability, nor do they establish that quarterback mistakes,
target selection or luck explain the weak association.

## What one observation represents

A candidate measurement is one recorded **CB–intended-receiver primary assignment
on one pass play**. We identify the intended receiver from the source's receiver
target flag and compare that player's ID with the CB's recorded assignment ID.
This is not a dataset of every route the CB covered. Two CBs can have assignments
involving the same target, so assignment records are not necessarily unique
offensive pass attempts. Missing assignments remain unknown.

| Sample component | Scope |
|---|---:|
| Observed games | 136 |
| Candidate primary CB-target assignments | 4,050 |
| Assignments with usable release separation | 4,030 |
| CBs contributing measured reference data | 177 |
| Fixed comparison cohort, at least 20 measured primary assignments | 94 CBs |
| Non-INT primary measurements for PD and coverage-score comparisons in that cohort | 3,273 |
| Recorded primary target assignments for INT rates in that cohort | 3,386 |
| Recorded primary-or-secondary target assignments for INT rates in that cohort | 3,652 |

The cohort is selected using the original measured-primary-target threshold and
then held fixed. The different outcome denominators are deliberate. Interception
rates include eligible recorded assignments without separation measurements;
coverage scores require usable geometry. Primary-or-secondary rates additionally
include recorded secondary matches. Neither rate is the official full-season
interception total divided by all targets or snaps.

## What adjusted separation measures

We measure the distance in yards between the assigned CB and intended receiver
at the same `pass_forward` tracking frame. This is separation at release, not
separation when the ball arrives or a post-catch closing distance. Release was
selected because arrival-event availability differed substantially by pass
outcome. Plays with ambiguous multiple release frames are not resolved by
arbitrarily selecting a frame.

The expected distance is a model reference, rather than a judgment of how close
the defender should have been. For each evaluated CB, we exclude all that CB's
records from both stages of the reference:

1. Fit an additive regression of release separation on route category, coverage
   scheme (Man/Zone/Other) and pass-depth band.
2. Add a receiver-by-scheme correction based on the other CBs' residuals. Its
   value is their residual sum divided by their record count plus 10, which pools
   sparse receiver evidence toward the contextual reference.

For assignment j involving CB i:

$$r_j=s_j-\widehat{s}_{-i,j}.$$

The CB's coverage score is the mean residual over their measured **non-interception
primary targets**. Lower scores mean less separation than the reference expected.
Negative scores are residuals, not negative physical distances. The reference
fits use geometry and context from the measured sample, including interception
plays, but do not use INT or PD labels as predictors. The CB score itself excludes
interception plays and does not award interception credit. This avoids direct
credit overlap; it does not make the comparisons independent of target selection
or other common sampling influences.

Rasul Douglas illustrates the calculation. Across 32 measured non-INT primary
assignments, mean observed separation was **4.097861 yards**, mean reference
separation was **5.361801 yards**, and the adjusted score was **−1.263940 yards**.
His assigned receivers were therefore approximately 1.26 yards closer than the
reference expected, on average. This does not attribute the entire difference
causally to Douglas. He also had five credited pass defenses on these assignments,
or 15.625 per 100. His zero interceptions on the broader selected assignments
must not be described as zero interceptions throughout the season.

## Interception and pass-defense findings

All three comparisons below use the same non-INT separation score and the same
94 CBs. Correlations give each CB equal weight. INT events are the actual CB's
`hadInterception` credit, not every defensive interception on that CB's play.
PD events are that CB's source `passDefensed` flags on C/I primary targets only;
the source also records PD flags on some interceptions, which we exclude here.
A PD flag is not a label for every incompletion created or suppressed by coverage.

| Outcome rate | Assignment records | Events | Pearson | Spearman |
|---|---:|---:|---:|---:|
| PD on non-INT primary targets | 3,273 | 299 | −0.198215 | −0.186283 |
| CB INT on primary targets | 3,386 | 45 | 0.043326 | 0.056203 |
| CB INT on primary-or-secondary targets | 3,652 | 49 | −0.003738 | −0.011775 |

Because lower separation scores mean tighter positioning, a negative correlation
would align tighter coverage under this measure with higher event rates. The
broader INT comparison shows almost no observed linear or rank association. The
primary-only result is also close to zero. This is the central descriptive
finding, rather than a demonstration that every interception reflects luck or
that true coverage ability is unrelated to interceptions.

The PD association is weak and in the expected negative direction. It provides
some supporting evidence that the proxy connects with a relevant defensive
outcome, without establishing that the proxy is a complete or stable measure of
coverage ability. PD is also much more frequent than INT in these comparisons;
differences in event frequency can affect how clearly associations are estimated.

## Uncertainty and the comparison between associations

The paired Bayesian bootstrap uses positive Dirichlet weights for the 136 observed
games, refits both reference stages, and retains the fixed cohort. Each draw uses
the same weights across outcomes, allowing a direct paired difference of
correlations. The final run contains 1,000 valid draws.

| Pearson statistic | Estimate | Lower 95% credible bound | Upper 95% credible bound |
|---|---:|---:|---:|
| PD correlation | −0.198215 | −0.297637 | −0.004517 |
| Primary INT correlation | 0.043326 | −0.118266 | 0.226587 |
| Primary-or-secondary INT correlation | −0.003738 | −0.141945 | 0.195920 |
| PD minus primary INT correlation | −0.241541 | −0.409835 | −0.001017 |
| PD minus primary-or-secondary INT correlation | −0.194477 | −0.377664 | 0.019129 |

Both INT bands include zero and extend in both directions. They support uncertainty
about the underlying association rather than an exactly zero relationship. The PD
band is negative, but its upper endpoint is very close to zero. The paired PD-minus-
primary-INT band is also narrowly below zero, whereas the broader-definition
difference includes zero. Consequently, the apparent stronger PD relationship is
not decisive across attribution definitions. Do not infer a difference merely
because one individual interval excludes zero while another includes it.

These bands are conditional on the observed games, chosen cohort and reference
model. They do not capture every attribution error, target-selection effect or
source of uncertainty about latent ability. Reweighting observed records also
does not generate new INT outcomes for CBs with no observed INTs. Linear reference
predictions became negative in 427 draws, with at most six affected records in a
draw; those predictions were reported and not clipped. Borderline endpoints from
1,000 draws should not determine a strong article claim by themselves.

## Consistency of the coverage score across periods

We rebuilt the reference independently within weeks 1–4 and weeks 5–9 and compared
CB scores averaged over non-INT primary targets. The main exploratory threshold
was at least ten such measurements in each period, leaving 68 CBs.

| Minimum measurements in each period | CBs | Pearson | Spearman |
|---|---:|---:|---:|
| 5 | 87 | 0.132490 | 0.152712 |
| 10 | 68 | 0.107802 | 0.126503 |
| 15 | 38 | 0.123363 | 0.162928 |
| 20 | 14 | 0.499410 | 0.547253 |

The main check shows weak observed consistency, with similar results at thresholds
five and fifteen. The stronger result among fourteen high-volume CBs is a small,
selected-subgroup finding; it is not a reason to change the main threshold after
seeing the results. Small samples, changing opponents and assignments, genuine
performance changes and reference error could contribute to instability. This
exercise cannot separate them or supply a precise latent-reliability estimate.

Weak consistency is a substantive limitation: if the proxy does not reliably
capture a persistent coverage characteristic, its near-zero relationship with
INT rate cannot decisively test whether INT rate identifies that characteristic.
Do not mechanically correct the INT correlation using this split-period coefficient.

## What the passer-reference check establishes

The reference pool contains 4,369 recorded primary-or-secondary target assignments
across 177 CBs. For each evaluated assignment, both pooled and passer-specific
estimates exclude every record from its CB and every record from its game.
The evaluated outcome remains CB-credited INTs, not all QB interceptions or a
charting label for a bad throw. Training may include later games within the
observed window, making this retrospective rather than prospective forecasting.

The passer reference pools its other-CB, other-game event rate toward the similarly
excluded global rate. Strengths 25, 50 and 100 denote increasing reliance on the
global reference. On the same 3,652 study assignments with 49 CB interceptions:

| Reference | Expected INTs | Log loss | Brier score |
|---|---:|---:|---:|
| Pooled | 47.660260 | 0.071508 | 0.013246 |
| Passer, strength 25 | 46.925142 | 0.074796 | 0.013305 |
| Passer, strength 50 | 46.909669 | 0.073077 | 0.013276 |
| Passer, strength 100 | 46.957386 | 0.071951 | 0.013253 |

The pooled reference has the lowest observed loss on both measures. Retain it as
the main reference and the passer versions as sensitivity checks. We have not
estimated uncertainty around these loss differences or established an optimal
pooling strength. Similar expected and observed aggregate event counts do not
validate assignment-level predictions by themselves.

Coverage-score correlations with excess INTs per 100 targets were also small:
Pearson −0.003447 for pooled and 0.031622 for passer strength 50. Those excess-rate
statistics do not inherit the earlier correlation bands. The model comparison
does not establish that QB identity or mistakes are unimportant. Passer identity
is not itself a measurement of poor throws, and peer matchup mixtures can affect
the reference. An excess relative to it does not isolate causal CB contribution
or luck.

## Boundaries for interpretation and editorial handoff

The working hypothesis is that offensive mistakes, target choices and matchup
difficulty can make interception rates an incomplete indicator of coverage.
The current evidence is consistent with that concern but does not identify those
mechanisms or quantify their relative importance.

| Statement | Status |
|---|---|
| INT rates barely tracked adjusted release separation in this sample | Supported descriptive finding |
| Tighter adjusted separation was modestly associated with more recorded non-INT pass defenses | Supported descriptive finding |
| PD rate clearly tracks coverage better than INT rate across definitions | Not established by the paired intervals |
| This passer-specific reference improved prediction | Not observed in the evaluated comparisons |
| Quarterback mistakes or luck explain most interceptions | Not established |
| Strong CBs deter targets | Plausible mechanism, not tested by this targeted-pass analysis |
| INT rate fails to identify underlying CB quality generally | Not established with this proxy and sample |

Untargeted routes and target avoidance have not been measured. The cohort's 64
credited interceptions include fifteen outside confirmed primary-or-secondary
target matches; those fifteen are not added to the assigned-target numerators,
and their attribution status is not evidence of luck. The study covers nine weeks
of one season, and the thresholds select players with recorded targeting exposure.
Film validation and a second tracking-season analysis have not been completed.

The defensible research conclusion is therefore: **we did not find clear alignment
between interception rates and this coverage proxy in the observed sample, while
proxy instability and sampling limitations leave the broader question unresolved.**
Writing and marketing can translate this into an accessible account while keeping
these distinctions intact. This note does not specify an article headline or rank
the best CBs.

## Reproducibility references

- [Current analysis notebook](../notebooks/03_tracking_exploration.ipynb)
- [Notebook guide and checkpoint](notebook_guide.md)
- [Coverage correlations and event counts](../data/processed/cb_context_correlations_2022.csv)
- [Paired uncertainty results](../data/processed/cb_context_uncertainty_2022.csv)
- [Period consistency results](../data/processed/cb_repeatability_2022.csv)
- [Passer model comparison](../data/processed/cb_passer_reference_checks_2022.csv)
- [Excess-reference correlations](../data/processed/cb_excess_reference_correlations_2022.csv)

The new session's plots reproduce and explain these existing analyses; they are
not independent replications or additional evidence. No new model was fitted to
obtain a preferred correlation for this interpretation note.
