# 2023 tracking: identity, outcome and sample-selection audit

Prepared December 6, 2026. This advances the independent-season extension but does
not establish receiver–CB responsibility or complete the thesis test.

## Sources and reproducibility

The public 2023 PBP and FTN files, plus NGS receiver context, were collected using
the existing collector. The validated context contains 47,399 regular-season PBP
rows across 272 games, with 46,025 charting matches and 1,374 unmatched rows retained.
This is an all-play context table, not 47,399 pass attempts or CB targets.

The separate pointer `data/staging/context/latest_2023.json` identifies the archived
source manifest and immutable staging directory. The original `latest.json` still
points to the original 2022 context snapshot. Source bytes, schemas, HTTP metadata
and SHA-256 hashes are recorded by the collector.

```bash
uv run --locked python scripts/collect_context_data.py --seasons 2023 --pbp-seasons 2023 --max-week 18 --pointer-name latest_2023.json
uv run --locked python scripts/prepare_bdb2026_context.py
```

The new collector option changes only the pointer filename; its default remains
`latest.json`. Missing charting stays missing, not false. Source attribution and
terms remain those recorded in the source manifest and acquisition documentation.

## Joins and actual interception credit

| Preparation check | Result |
|---|---:|
| Downloaded 2023 tracking plays | 14,108 |
| Matched to public PBP by game/play key | 14,108 |
| Matched to FTN charting context | 14,108 |
| Tracked target-receiver records missing a GSIS mapping | 0 |
| Conflicting target IDs where both sources identify a receiver | 0 |
| Tracked passer-role records missing | 3 |
| Conflicting tracking-role versus PBP passer IDs | 15 |
| Eligible joined plays missing a PBP credited passer ID | 0 |
| Non-nullified, outcome-consistent joined plays | 14,107 |
| Defensive-CB player-play observations | 37,500 |
| Actual INT credits identified among those observations | 140 |

Numeric tracking IDs are mapped through the validated NFL-ID–GSIS bridge. Player
names are retained for review, not used to guess matches. Every defensive CB
observation has an ID mapping. The actual interceptor comes from PBP's credited
interceptor identity, not from proximity, a ball endpoint or the source's general
defensive-coverage role.

Of the supplement's 338 interception-labeled plays, one was nullified and is
excluded from credit scope. Among the 337 remaining plays:

| Credited interceptor in the tracking input | Plays |
|---|---:|
| Tracked defensive CB | 140 |
| Other tracked player | 193 |
| Interceptor not included in the input | 4 |

The 140 events are not a claim about the full-season official CB total. They refer
to included plays and CBs represented in the input with a defensive coverage role.
They also are not yet assigned-target interception events: the CB's responsibility
for the intended receiver remains unresolved. Do not divide them by arbitrary
nearby-receiver counts and describe that as an attributed INT-per-target rate.

## Why the tracking Passer role is not always the actual thrower

All 15 passer disagreements are consistent with trick-pass or direct-snap
descriptions. For example, the tracking role identifies Justin Herbert on a play
whose PBP credits Keenan Allen with a touchdown pass; another identifies Nick
Chubb on a direct snap followed by a credited Deshaun Watson pass.

For identity context, `analysis_passer_gsis_id` therefore uses the PBP credited
thrower on eligible plays. The original tracking identity and disagreement flag
remain alongside it. This is a source-based role distinction, not name-based
reconciliation or inference about QB fault. The original role's coordinates must
not be silently treated as the actual thrower's coordinates on these plays.

Two non-nullified plays have no tracking passer-role record but have PBP credited
passer IDs. The third missing-role play is the nullified interception, which also
has no resolved PBP pass outcome or passer. The review CSV retains all fifteen
disagreements plus all three missing-role plays, for eighteen review rows.

## Outcome consistency

There are zero C/I/IN disagreements where PBP resolves a pass outcome. The single
unresolved PBP outcome is the nullified interception. It is a source play outcome
followed by a no-play penalty, not an interception to add to the numerator.

The CB observation table uses nullable `actual_CB_INT_credit`. It assigns false
only when eligible PBP establishes a non-interception or identifies a different
interceptor, and true only for the identified CB. Unknown or ineligible credit
would remain missing. All 37,500 currently included defensive-CB observations have
known credit under these checks. This does not supply receiver assignment labels.

## The tracking sample is selected, despite covering every game

The PBP comparison universe is explicitly defined as REG 2023 weeks 1–18,
`pass_attempt = 1`, `sack = 0`, `qb_spike = 0`, not a `no_play` row, with a resolved
C/I/IN outcome. It contains 18,248 attempts. This is an audited analytical filter,
not an assertion that every provider's published attempt totals must equal it.

| PBP outcome | Defined PBP attempts | Present in tracking | Tracking share |
|---|---:|---:|---:|
| Completion | 11,808 | 9,738 | 82.5% |
| Incompletion | 6,010 | 4,032 | 67.1% |
| Interception | 430 | 337 | 78.4% |
| Total | 18,248 | 14,107 | 77.3% |

These differing inclusion rates show that the tracking plays are not an
outcome-neutral sample of the defined PBP pass universe. An eventual study must
describe this selection and compare relevant context, not claim complete
full-season coverage merely because all 272 games appear. Reweighting alone is
not assumed to reconstruct unobserved receiver–CB geometry. The separate
post-throw defender selection described in the compatibility audit still applies.

## Prepared files and next gate

- [Joined play context](../data/staging/bdb2026_context/play_context_tracking_2023.parquet)
- [CB credit observations](../data/staging/bdb2026_context/CB_credit_observations_2023.parquet)
- [Join audit](../data/staging/bdb2026_context/join_audit.json)
- [Defined PBP pass coverage](../data/staging/bdb2026_context/tracking_PBP_pass_coverage.csv)
- [Interception credit audit](../data/staging/bdb2026_context/interception_credit_audit.csv)
- [Identity/outcome review rows](../data/staging/bdb2026_context/source_identity_outcome_review.csv)

The next gate is assignment validation: use the explicit 2022 assignments to
evaluate any proposed geometric approximation, including its errors by scheme
and on held-out games, before transferring it to 2023. Known player identity and
interception credit do not establish coverage responsibility. No new 2023
coverage score, CB-target denominator or INT correlation has been produced here.
