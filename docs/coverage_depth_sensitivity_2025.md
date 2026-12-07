# Early-depth partial-correlation sensitivity: fixed 2025 cohort

This sensitivity follows the analyst's observed results: early completion percentage
and early target-weighted aDOT correlate at −0.6749; the main unadjusted cross-period
Pearson is −0.1980, and controlling linearly for early aDOT gives −0.1443. The original
unadjusted comparison remains primary. This is exploratory, not a newly blinded test.

## Exact question

Does the cross-CB linear association between early completion percentage allowed
and later INT density remain after removing their linear associations with early
average target depth? Use the same 63 CBs, with complete depth, without changing
exposure eligibility, adding controls, or selecting a model by its resulting sign.

Regress each variable on an intercept and early target-weighted aDOT, giving every
CB equal weight. Correlate the two residual vectors. Residualize both variables;
correlating only residualized completion percentage with raw INT density is not
the same partial correlation. This is a descriptive projection using the observed
sample, not a pre-throw forecast or a causal estimate of coverage skill.

## Conditional uncertainty

Reuse exactly the 1,000 paired observed-game weight draws from the existing 2025
uncertainty procedure, seed 42: independent positive Dirichlet(1) weights within
each period, shared across CB records in the same game. Keep cohort membership fixed.

Recompute source completion/INT rates and early target-weighted aDOT in each draw.
Re-estimate both equal-CB-weight linear projections in each draw, then calculate
partial Pearson. Unknown positive-target depth stops the calculation rather than
silently changing the cohort. Zero-variance controls/residuals yield undefined
statistics, not fabricated zero correlations.

Save unadjusted Pearson, partial Pearson and their paired difference (partial
minus unadjusted), with conditional 2.5th/97.5th percentiles and valid-draw counts.
The unadjusted draws must reproduce the existing saved main-correlation draws.
The coefficient difference is a sensitivity description, not the proportion of
an effect caused by depth. Do not add nonlinearities, later depth or other
controls in response to this result.

## Limits and record

Early aDOT is a rounded source average. It does not capture each target's depth
distribution, receiver quality, QB, scheme, alignment or later target mix. The
partial coefficient therefore does not isolate true CB ability. INT density is
still a source count ratio with unverified exact play-set alignment. Conditional
game-weight uncertainty does not repair missing source appearances or charting
discrepancies. All original source counts and previous outputs remain unchanged.

Reproduce with `OPENBLAS_NUM_THREADS=1 uv run --locked python scripts/coverage_depth_sensitivity_2025.py`.
The open notebook is not overwritten; load the resulting table in notebook 02.
