# Cornerback Paradox Research Plan

**Local status update — December 6, 2026:** the targeted 2022 pilot is documented,
but the broader thesis question is not adequately answered. Active work continues
in [notebook 04](../notebooks/04_coverage_measurement_extension.ipynb). The
[compatibility audit and measurement-extension plan](bdb2026_compatibility_audit.md)
record the full 2023 source audit and broader 2022 assignment preparation. This
document retains the original research design and earlier source-discovery record;
the [pilot interpretation](results_interpretation_2022.md) records results already
obtained. The linked editable page below has not been updated by this local note.

The original design below is retained as a historical record. The current
completion scope is in [Notebook 15](../notebooks/15_complete_numerical_study.ipynb)
and the [publication checklist](publication_readiness.md). Film review is excluded.

**Thesis question: Do the best cornerbacks really get the most interceptions?**

The article keeps the question **Do the best cornerbacks really get the most interceptions?** as its hook. The research question is whether interception rate is a reliable indicator of coverage quality once quarterback errors, target choices, receiver difficulty and other measured context are considered. Independently measured coverage provides the benchmark. The working hypothesis is that non-CB influences substantially affect interception rate; whether they outweigh the relationship with CB coverage must be estimated. The study does not frame interceptions as evidence of a separate skill.

# Article structure

Open with the interception leaders and ask whether the leaderboard identifies the strongest coverage. Compare how much separation each CB allowed relative to expectation, how often they independently disrupted a completion, and how their observed interception rate changes after accounting for QB, receiver and situational context. Show targeting exposure so a player’s opportunities are visible. A coverage-versus-context-adjusted-interception graphic should test the validity of interception rate as a coverage indicator. End with the strength and limits of that evidence, allowing the findings to support, weaken or leave the indicator’s usefulness uncertain.

# The mechanism we are investigating

Interception totals combine playing time, the chance of being targeted, and interception conversion when targeted. A strong cornerback might prevent a throw, defend a difficult receiver closely, and finish with few interceptions. A player with more opportunities might record more interceptions. These are hypotheses to test, not conclusions already established.

```math
I_i=S_i\left(\frac{T_i}{S_i}\right)\left(\frac{I_i}{T_i}\right)
```

Here I is interceptions, T is targets, and S is defensive snaps over the same window. The identity requires positive denominators. For avoidance research, coverage routes or pass-coverage snaps would be a better opportunity denominator than all defensive snaps.

# Defining best independently of interception counts

The proposed coverage benchmarks are **separation allowed relative to expectation** and **non-interception incompletion creation or suppression**. They remain separate measurements rather than an arbitrarily weighted score. Compare them with interception rate and excess interceptions relative to a contextual baseline. Benchmark definitions must not award points for interceptions when the purpose is to evaluate what interceptions tell us.

Separation is a candidate measurement, not an established complete measure of cornerback quality. Scheme can deliberately concede short underneath space; coverage distance must be interpreted with route, depth, timing and assignment.

# Comparing a receiver with their own baseline

For a route or target j, estimate expected separation using that receiver’s performance in comparable situations against other defenders. Exclude the evaluated CB matchup from a simple comparison baseline. For a forecasting claim, use only information available before the evaluated play. A full-season retrospective baseline is acceptable for a descriptive comparison if labeled accordingly.

```math
r_j=s_j-\widehat{\mathbb{E}}\left[s_j\mid\text{receiver, route, depth, alignment, coverage context}\right]
```

Observed separation is s. A negative residual r means the receiver obtained less separation than expected. For example, an expected 3.5 yards and observed 2.0 yards gives a residual of −1.5 yards. This is an illustration, not an observed project result.

```math
B_i=-\frac{\sum_{j\in i}w_jr_j}{\sum_{j\in i}w_j}
```

B is the separation-based CB benchmark: higher values mean less separation allowed than expected. Equal weights are the transparent starting point. Also report a fixed, context-adjusted measure of unusually large separation allowed; a good mean can conceal repeated poor coverage. Choose the tail definition before comparing named players, report its denominator, and do not equate it with a charted blown assignment. Retain opportunity counts and uncertainty for both the mean and tail.

# What matchup adjustment must include

| Factor | Why it matters | Proposed treatment |
|---|---|---|
| Receiver identity and ability | Some receivers create more separation against many defenders | Compare the same receiver across CBs and situations |
| Actual assignment | The opponent’s leading receiver is not necessarily the CB’s assignment | Use attributed receiver–defender pairings; retain assignment confidence |
| Receiver role | WR1 labels vary by week and usage | If used, define the label before the game from prior usage; actual pairings remain preferable |
| Route and depth | A screen and a deep outside route create different distance patterns | Model separately or adjust where observations exist |
| Slot or outside alignment and motion | Releases and available space differ | Include measured alignment and motion |
| Man or zone coverage and help | Nearest defender and responsible defender can differ | Separate coverage types and label shared or ambiguous responsibility |
| Pressure and throw timing | The pass rush and QB decision affect how long a receiver can separate | Include available context; distinguish total performance from context-adjusted performance |
| Down and distance | Conceding an underneath completion can be a sensible defensive choice | Interpret separation with the coverage objective |

A possible later model uses receiver effects, CB effects and contextual variables. It requires enough overlap in matchups to distinguish receiver difficulty from CB performance. Partial pooling can reduce extreme estimates from sparse assignments. Adding variables does not automatically remove confounding.

# What separation can actually measure

**The measurement moment matters.** The main separation comparison focuses on passes thrown toward attributed matchups, whether completed or incomplete. Keep interceptions as an explicit outcome category and verify which outcomes the separation provider actually measures. Separation at the route break, QB release and catch point answers different questions; choose one consistent moment. A separate all-route analysis, if feasible, is needed to evaluate coverage on untargeted opportunities.

The public Next Gen Stats definition measures distance from a WR or TE to the nearest defender at the catch or incompletion. It is a targeted-pass measure, not a measurement of every route. The nflverse receiving data are weekly player summaries, with season summaries identified by week zero; NGS also applies minimum-attempt eligibility. These fields do not supply a complete receiver–assigned-CB matchup table. [NGS dictionary](https://nflreadr.nflverse.com/articles/dictionary_nextgen_stats.html) · [Loader and eligibility](https://nflreadr.nflverse.com/reference/load_nextgen_stats.html)

Consequently, receiver weekly separation can describe receiver context, but it cannot be assigned wholesale to one cornerback. A receiver may face several defenders during a game. Nearest-defender distance also cannot establish that a CB “got lost”; assignment or film evidence is needed to distinguish a mistake from intentional space or shared responsibility.

# The selection problem we must address

Quarterbacks choose where to throw. If strong coverage prevents a target, targeted-pass separation omits that successful coverage opportunity. A CB might have a few open targets among many well-covered untargeted routes. Comparing only those few targets could misrepresent their overall coverage.

For the main targeted-pass comparison, state explicitly that coverage is evaluated conditional on a throw. For the separate avoidance question, the preferred sample includes attributed coverage opportunities whether targeted or not. A receiver receiving few targets is not enough to distinguish CB deterrence from that receiver’s role, quarterback progression or other defensive matchups. Do not represent unobserved routes as zero separation or zero targets.

# Incompletions created and circular definitions

An incomplete pass may reflect direct CB disruption, inaccurate quarterbacking, a drop or another mechanism. Direct charting is needed for the label **incompletion created by the CB**. Where only outcomes and context exist, label the result **completion suppression relative to expectation**.

Provider definitions must be checked for interception credit. PFF describes positive coverage plays as including interceptions, knockaways and coverage that forces a missed throw. A benchmark containing the interceptions we are trying to explain would make part of the association circular. Exclude interception credit from the incompletion benchmark, and examine separation on non-interception targets as a sensitivity check. [PFF methodology](https://www.pff.com/news/pro-pff-data-study-coverage-vs-pass-rush)

Even separate metrics measured on the same targets can share outcome selection and denominators. Where feasible, build a coverage benchmark in one game window and evaluate interception production in another, while reporting the extra uncertainty from splitting a rare outcome.

FTN’s documented fields include receiver drops, throwaways, catchable-ball, contested-ball and interception-worthy flags. These can help describe mechanisms where coverage exists, but the published charting dictionary does not identify a responsible CB for a forced incompletion. Its catchable-ball definition excludes defended-away throws, so an uncatchable flag alone cannot distinguish QB inaccuracy from defensive disruption. We still need matchup attribution and provider coverage checks. [FTN dictionary](https://nflreadr.nflverse.com/articles/dictionary_ftn_charting.html)

# Metrics and their roles

| Metric | Definition | Role in this study |
|---|---|---|
| Raw interceptions | I | Article hook and volume comparison |
| Observed interception rate | 100 times I divided by T | Potential indicator of coverage quality whose validity is being tested |
| Contextual excess interceptions | 100 times observed minus expected picks, divided by T | Picks per 100 targets above the chosen QB–receiver–situation baseline |
| Targeting rate | T divided by attributed coverage opportunities | Separate avoidance analysis; all defensive snaps are a weaker proxy |
| Adjusted mean separation | Separation residual averaged over measured attributed targets | Typical coverage tightness relative to expectation |
| Large separation allowed | Share of measured targets above a prespecified contextual residual threshold | Tail-risk check; not proof that a defender lost the assignment |
| Charted forced incompletions excluding interceptions | Attributed non-interception forced incompletions divided by eligible targets | Directly charted disruption if available with a clear provider definition |
| Non-interception completion suppression | Expected versus observed completions on a consistently defined non-interception sample | Weaker proxy if direct charting is unavailable; not direct causal credit |
| Yardage suppression | Observed yards allowed relative to a contextual baseline | Secondary check; incomplete source yardage sums cannot be treated as complete totals |

Do not combine these into a single weighted score until the weights and their interpretation are justified. Keep the primary benchmark and secondary outcomes visible separately.

# Interceptions relative to the matchup baseline

For each eligible attributed target j, estimate a reference probability p0 using comparable QB, receiver and situational information. Do not use the focal CB’s identity or their own observed interceptions to fit their reference expectation. Avoid same-play leakage and evaluate calibration on held-out observations or an appropriate cross-fitting design. Receiver and QB tendencies need enough data or partial pooling; simply averaging their career interception rates is not a valid matched baseline.

```math
E_i=\sum_{j\in i}\widehat p_{0j},\qquad X_i=100\frac{I_i-E_i}{T_i}
```

E is expected interceptions and X is excess interceptions per 100 targets, expressed in percentage points. Hypothetically, four interceptions from 100 targets with two expected is an excess of two interceptions per 100 targets. This is an illustrative calculation, not a fitted project result.

The observed and expected events must match. An interception thrown toward a CB’s assignment may be caught by a safety or another defender. Distinguish interceptions on a covered target from interceptions personally credited to the CB; choose one definition and use it consistently in the observed numerator, training outcome and expected probabilities.

Use **two distinct model questions** if separation is available. A baseline without the focal play’s separation assesses interception rate relative to offensive and situational difficulty, retaining the coverage pathway. A baseline additionally conditioning on separation evaluates the relationship remaining once receiver openness is held fixed. Coverage can itself change separation and can induce difficult throws or target decisions. Distinguish unforced offensive errors from responses to coverage where evidence permits; indiscriminately adjusting for all realized errors or separation can remove part of the CB contribution. These are diagnostic specifications for the validity of the coverage indicator.

An above-baseline rate is evidence of excess production under the model, not direct proof of forcing interceptions or a measurement of luck. Report model and sampling uncertainty, check the tail of separation allowed and use charting or a bounded film audit to investigate unusual cases. Avoid assigning causal credit from residuals alone.

# Proposed hypotheses and evidence

**Main article question:** Does interception rate reliably reflect coverage quality after accounting for measured quarterback errors, target choices, receiver difficulty and situational influences? First measure coverage with separation relative to expectation and non-interception disruption. Then assess the raw and context-adjusted relationships with interception rate. If higher B means tighter coverage, the predicted association is positive; with separation residual itself, it is negative. The question is the validity of interception rate as an index of coverage quality.

**Behavioral hypothesis:** Higher coverage benchmark B is associated with a lower subsequent targeting rate after measured exposure and assignment context are considered. The expected coefficient is negative. Prefer a prior-window benchmark and a later-window targeting outcome where coverage and sample size allow.

**Context sensitivity hypothesis:** A substantial part of the apparent association, player ranking or variation in interception rate may reflect QB and receiver characteristics, target decisions and easier or harder situations. Estimate how adjustment changes the relationship with independent coverage benchmarks. Above-expected interceptions are a diagnostic under a specified model, not evidence of a separate ability and not automatic CB credit. The optional comparison below asks whether rates align with coverage more closely than counts do.

```math
\Delta=\rho_s\left(B,I/T\right)-\rho_s\left(B,I\right)
```

Here rho_s is Spearman rank correlation with tie handling. A positive difference means the rate aligns more closely with the chosen benchmark in the same comparison sample. Compare both correlations on the same eligible players. A paired resampling design can quantify uncertainty, with its sampling unit chosen to preserve relevant game and player dependence. Target-based cutoffs change the sample and may exclude the most avoided players; report that selection explicitly.

# Deciding what the results support

Assess effect direction, magnitude, uncertainty and stability. Define the target universe, primary coverage benchmarks, observation window, minimum samples and treatment of uncertain assignments before selecting the final specification. Larger samples reduce random uncertainty; they do not repair attribution errors, confounding or a coverage measure that excludes successful untargeted routes.

Report the coverage-alignment and context-adjustment results, including null or imprecise estimates. If high interception rate remains associated with independently measured strong coverage after defensible adjustment, the rate has evidence of usefulness as an indicator in this sample. If the relationship weakens materially, report how offensive or situational context affected that usefulness. High interception rate alongside poor containment does not establish strong coverage; an unexplained model residual does not establish a separate skill. A weak association also does not prove that every interception was luck. Use independent windows, attribution evidence and uncertainty to assess the stability of the indicator.

We can estimate a quantitative relationship. What remains uncertain is how closely the benchmark captures underlying coverage ability and how much of the association reflects selection, scheme, opponent behavior or measurement error.

# Data we have and data still needed

| Component | Verified project position | Next preparation work |
|---|---|---|
| 2025 defensive counts and snaps | Validated tables with 1,812 observed CB player-games and 203 player-seasons | Continue source completeness audit; four games contain no CB source records |
| 2026 defensive inputs | Refreshed; the same three exposure discrepancies still block validated publication | Keep as optional current context; verify snap and participation resolutions |
| Receiver baseline separation | Archived NGS summaries for 2022, 2025 and 2026; 3,671 regular-season summary rows with scope labels | Use as receiver context only; do not attribute an entire receiver week to one CB |
| 2022 play and charting context | 23,673 PBP rows across 136 games in weeks 1–9; 19,978 FTN matches | Retain unmatched charting and define target eligibility during analysis |
| Player identifier bridge | 11,941 unique NFL-ID links to GSIS and PFR IDs | Validate against the tracking sample; use source-era positions for historical CB classification |
| Receiver–CB attribution | Primary and secondary matchup columns verified in a public 2025-release archive; official download removed | Audit assignment completeness and responsibility in a one-week pilot |
| Separation on attributed routes or targets | Not yet measured; a 2025-release archive and official 2026 tracking are accessible candidates | Validate synchronized frames, included players and outcomes before selecting the study sample |
| Untargeted routes and coverage opportunities | Not validated; the 2026 output tracks selected players on included pass plays | Audit the 2025 archive for all-route exposure; do not infer avoidance from the selected 2026 output |
| Route and scheme context | 2026 Analytics documents routes and scheme; 2022 FTN context already staged | Match context to the chosen tracking season and retain unmatched records |
| Film validation | Not performed | Consider a bounded audit of unusual and ordinary cases |

The nflverse participation dictionary lists players on the field, route and coverage context, but does not document an assigned receiver–CB mapping or separation field. Its FTN participation data from 2023 onward are published after the postseason, so the current 2026 season cannot be assumed to have the same availability as completed seasons. [Participation dictionary](https://nflreadr.nflverse.com/articles/dictionary_participation.html) · [Availability schedule](https://nflreadr.nflverse.com/articles/nflverse_data_schedule.html)

# Selected free data route

Use free sources and prioritize adequate matchup measurement over the current season. The official **2025 Big Data Bowl download has been removed at the host’s request**, but public Kaggle archives still list all 13 files. A direct read of the [Alexander Meau archive](https://www.kaggle.com/datasets/alexandermeau/nfl-big-data-bowl-archived-data-2025) confirms 136 games from **2022, weeks 1–9**, and the player-play table contains primary and secondary coverage matchup columns. These are preliminary source checks; tracking and assignment quality still require a pilot. Preserve the original NFL/PFF attribution and terms; the mirror’s uploader-selected license does not establish replacement rights. [Original dictionary](https://www.kaggle.com/c/nfl-big-data-bowl-2025/data) · [Original rules](https://www.kaggle.com/c/nfl-big-data-bowl-2025/rules)

Public supporting data are collected and staged with source hashes and audits. The 2022 PBP–FTN join preserves all pilot-window PBP rows and leaves unmatched flags missing. Of 8,859 rows with a receiver ID, 8,829 match FTN and 30 do not. These are preparation counts, not final analytic sample sizes. No coverage score, model or CB-created incompletion label has been produced.

The official [2026 Analytics release](https://www.kaggle.com/competitions/nfl-big-data-bowl-2026-analytics/data) is an alternative with 37 listed CSV files, before/after-release tracking and a supplementary table whose preview includes completions, incompletions and an interception. Its training filenames identify the **2023 NFL season**; extra 2024 supplementary records are not proof of matching public tracking. The coverage-role label does not identify an assigned receiver–CB pair, and selected-player tracking does not establish all-route avoidance. Begin with one input/output week and supplementary context if using this alternative. Our installed nflreadpy supplies outcomes, receiver summaries, charting and participation context, but its available loaders do not provide raw tracking or explicit receiver–CB assignments. Keep the 2022 and 2023 candidates separate until one pilot meets the measurement requirements.

Existing 2025 and 2026 sources can support clearly separated current context. They are not substitutes for missing contemporary matchup-level measurements. No paid access is planned.

# Preparation decision before analysis

First establish whether suitable attributed matchup and separation observations can be obtained. If available, build the receiver-adjusted coverage benchmark and retain assignment and data-quality labels. If unavailable for 2025 and 2026, either use a defensible older or smaller sample with suitable data, or narrow the current result to interception opportunity and explicitly conditional coverage proxies. Neither weekly receiver separation nor a WR1 label can manufacture the missing matchups.

Collection, cleaning, identifiers, attribution labels and validation remain the preparation work. The analyst decisions are the final operational definition of best, comparison sample, hypotheses, model assumptions and interpretation. This plan proposes those choices without presenting them as findings.
