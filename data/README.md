# Data and saved results

Only the aggregate tables in `processed/numerical_study/` and the reference
bibliography are included in the public repository handoff. These support
Notebook 15 and verification of the published artifacts without raw data.

Raw data, staging tables, snapshots, fitted-model checkpoints and original
player/play-level records remain local and are excluded by `.gitignore`.
Do not add those directories to a commit to make the full pipeline run.

- `python scripts/check_public_results.py`: check published output hashes,
  result identities, code fingerprints and embedded chart previews.
- `python scripts/run_checks.py`: the same checks plus tests that use synthetic
  fixtures and temporary files; source datasets are not required.
- `python scripts/run_complete_study.py`: full local snapshot audit and export;
  requires the separately acquired source and checkpoint files.

The first two commands do not reproduce estimates from raw inputs.
See [reproduction modes](../docs/reproducibility.md) and
[third-party notices](../THIRD_PARTY_NOTICES.md).
