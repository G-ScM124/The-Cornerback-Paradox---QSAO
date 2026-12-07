# BDB 2026 compatibility audit and measurement extension

Audited December 6, 2026. This is preparation for the next research phase, not a
completed answer to the thesis. The existing 2022 results remain a pilot.

## Decision

The downloaded BDB 2026 files provide a substantially larger **2023** tracking
sample, but they are **not a drop-in replication** of the 2022 assigned-CB analysis.
They lack explicit receiver–CB responsibility and individual INT/PD credit fields.
Pre-throw geometry is widely available; post-throw output covers a selected subset
of defenders. Do not pool these observations with the original attributed targets
or label the nearest CB as responsible without validation.

The next measurement step is to use the explicit 2022 assignments more fully,
including receivers who were not targeted. This tests a central weakness in the
pilot's targeted-only coverage proxy. The broader 2022 table has been prepared;
no new score or preferred interception correlation has been selected.

## What was read and verified

All 37 downloaded files were read: 18 input/output pairs and the supplement,
totaling 863,837,579 bytes. The input files contain 4,880,579 frame records; output
files contain 562,936. Each source file has a recorded SHA-256 hash and schema in
`data/staging/bdb2026_audit/source_inventory.json`.

| Local material | Season | Weeks | Games | Plays |
|---|---:|---|---:|---:|
| Supplement with matching input/output tracking | 2023 | 1–18 | 272 | 14,108 |
| Supplement without matching downloaded tracking | 2024 | 14–18 | 77 | 3,901 |

The 2023 dates run from September 7, 2023 through January 7, 2024. The later
calendar date does not make those games part of the 2024 season. Coverage of all
272 regular-season games does not establish coverage of every pass attempt:
14,108 is the provided tracking-play universe, whose selection still needs a
comparison with full public PBP. This download contains no 2025 or 2026 tracking.

| 2023 tracked pass outcome | Plays | Non-nullified plays |
|---|---:|---:|
| Completion | 9,738 | 9,738 |
| Incompletion | 4,032 | 4,032 |
| Interception | 338 | 337 |
| Total | 14,108 | 14,107 |

The interception counts here are **play outcomes**, not attributed CB picks.
Counting every interception play for each nearby CB would invent credit.

## Tracking quality and selection

There are 37,500 defensive-CB player-play records across 215 CBs. We require both
`player_position = CB` and an actual defensive coverage role/side. Position alone
would include 61 offensive records: 40 other-route-runner and 21 targeted-receiver
records. Those are not counted as CB defensive opportunities.

All 14,108 plays have exactly one targeted receiver, a receiver position at the
common final input frame, and complete receiver output of the documented length.
All 37,500 defensive-CB records reach that common final input frame with finite
coordinates. Only 13,254 (35.3%) also have complete selected output.

| Pass outcome | Defensive-CB input records | Complete selected CB output | Output share |
|---|---:|---:|---:|
| Completion | 25,719 | 8,316 | 32.3% |
| Incompletion | 10,873 | 4,509 | 41.5% |
| Interception | 908 | 429 | 47.2% |

This missingness is structural selection, not a failed join. Every output player
has an input record and the prediction flag, and every flagged player has output
of the expected length. Output availability differs by outcome and must not be
treated as a representative sample of all CB coverage or as evidence of target
avoidance. Twenty-nine included plays have no defensive CB input record.

The audit found zero duplicate player-frame keys within files, zero duplicated
player-play/play keys across files, zero gaps in individual input/output frame
sequences, zero nonfinite coordinate sequences, zero changing within-player-play
metadata values, and zero unmatched supplement play keys. All file weeks agree
with the supplement. These are tracking integrity checks, not assignment validation.

## Timing and attribution limits

Input and output frame IDs each start at 1. Their numeric IDs are not a common
timeline. The files have no tracking event or timestamp column identifying the
exact `pass_forward` or `pass_arrived` event used in the older dataset.

Retain the labels **last input frame** and **terminal output frame**. The source
describes pre-throw and airborne phases, but frame completeness alone does not
prove that those boundaries reproduce the older release and arrival events.
Any boundary alignment assumption must be documented and checked before pooling
measurements across editions. Ball-landing coordinates describe the realized
throw and must not enter a model presented as a pre-throw decision forecast.

| Needed for direct replication | Found in BDB CSV files? | Consequence |
|---|---|---|
| Explicit receiver–CB primary/secondary assignment | No | Coverage role does not identify which receiver a CB was responsible for |
| Actual player interception credit | No | Play-level `IN` is insufficient; join a validated interceptor source |
| Individual source pass-defense credit | No | Supplement cannot reproduce the pilot's PD comparison by itself |
| Targeted receiver and defensive player IDs/positions | Yes | Supports geometry and validated identity joins |
| Route of the targeted receiver, scheme and pass depth | Yes, with some missing context | Useful for context; not each untargeted receiver's route annotation |
| Exact release/arrival event labels | No | Boundary measurements need separate semantics and alignment checks |
| 2024 tracking corresponding to supplement rows | No | Do not manufacture it from metadata or assume it was downloaded |

Public PBP and charting have now been collected and joined through a separate
2023 snapshot. The [context audit](tracking_2023_context_audit.md) verifies all
14,108 play joins and identifies 140 actual tracked defensive-CB INT credits,
while preserving role disagreements and sample selection. These joins do not
provide receiver–CB responsibility. If an assignment approximation is needed,
first evaluate it against
the explicit 2022 assignments, report errors by scheme, and assess it on held-out
games. A geometry approximation must remain labeled as such in a 2023 study.

## Broader 2022 primary-assignment measurements prepared

The original data contain assignments on untargeted routes, which the targeted-only
pilot did not use to build each CB's average score. Preparation now retains
non-nullified, non-spike C/I/IN primary assignments, joins the actual assigned
receiver's player-play route information, and measures synchronized release geometry.

| Preparation item | Result |
|---|---:|
| Candidate primary assignments, C/I/IN | 18,942 |
| CBs represented | 186 |
| Candidate assignments with release coordinates | 18,824 |
| Non-INT assignments with usable geometry, route context and consistent teams | 18,223 |
| Known targeted among those non-INT assignments | 3,921 |
| Known untargeted among those non-INT assignments | 13,611 |
| Unknown target status among those non-INT assignments | 691 |
| Usable non-INT rows missing assigned-receiver depth/snap timing | 8 |

Unknown intended-receiver IDs remain unknown. An all-zero target flag on a play
without a known intended receiver is not silently relabeled as an untargeted
opportunity. The table also retains candidate rows with missing route context
or geometry, and the flags identify why they are not yet usable.

The new extraction recovered all 4,050 original targeted candidate keys and
reproduced all 4,030 previously measured distances, including the original
missing values. It found no mismatches between source CB/receiver teams and
the play's defensive/offensive teams, or between those teams and usable tracking
coordinates. The original processed data and models were not replaced.

The shared release/snap cache is about 1.4 MB and avoids repeating the nine large
raw scans for later measurement work. Cache reuse checks source file sizes and
modification times; it is not an additional byte-hash verification of the 8 GB
raw archive. A unique snap-ball position supports each assigned receiver's own
route depth, measured along the direction of play. Eight usable non-INT records
lack that context and retain missing values.

**Do not reuse the original `passLength` predictor as if it described every
assigned receiver.** On an untargeted assignment it describes a throw to somebody
else. The new table preserves `assigned_receiver_depth_at_release` separately.
Frames from snap to release are also retained for inspection, not automatically
added as controls: coverage can affect throw timing.

## Bounded next research steps

1. Inspect the broader route table and choose its measurement/context requirements
   before looking at new INT correlations. Specify the treatment of shared zone
   assignments and missing target/depth labels.
2. Define a route-appropriate coverage reference. First compare period consistency
   with the pilot on the same original cohort; also report what eligibility based
   on coverage opportunities would include. Do not choose the threshold or model
   because it creates the preferred interception relationship.
3. If the revised benchmark has adequate support, compare it with the same attributed
   2022 INT outcomes and uncertainty procedure. Better period consistency would be
   evidence about measurement, not proof of latent ability or causality.
4. Build and validate a 2023 attribution/identity strategy, including the selected-play
   universe and phase boundary. Replicate separately before considering pooling.
5. Use directly supported context to investigate bad throws or target avoidance.
   More data, an improved proxy and a near-zero association would still not identify
   a mechanism without the relevant measurements.

This sequence advances the research instead of presenting the pilot as complete.
If the larger or revised tests remain inconclusive, document that result; there
is no requirement for the data to confirm the working hypothesis.

## Files and commands

```bash
uv run --locked python scripts/audit_bdb2026.py
uv run --locked python scripts/prepare_all_route_tracking.py
```

- [Audit summary](../data/staging/bdb2026_audit/summary.json)
- [Tracking outcome coverage](../data/staging/bdb2026_audit/tracking_by_outcome.csv)
- [Supplement tracking coverage](../data/staging/bdb2026_audit/supplementary_tracking_coverage.csv)
- [Broader 2022 assignment table](../data/processed/cb_primary_route_release_2022.parquet)
- [Broader table quality counts](../data/processed/cb_primary_route_release_2022_audit.csv)
- [Broader table metadata](../data/processed/cb_primary_route_release_2022_metadata.json)
- [Period sample support before modeling](../data/processed/cb_primary_route_period_support_2022.csv)
- [Measurement extension notebook](../notebooks/04_coverage_measurement_extension.ipynb)

The scripts read existing files; this audit downloaded nothing and fitted no new
coverage or interception model. Data still use their original source terms.
