# Publication and repository handoff

The feasible quantitative research is complete for the stated exploratory scope.
The technical handoff is a release candidate pending owner and project-manager
review. The broader question about latent coverage ability remains uncertain.

## Prepared locally

- A current visual/numerical entry point with seven figures and full result tables.
- Numerical tests, leakage checks, frozen source fingerprints and independent calculations.
- A fresh-checkout check that needs no third-party datasets and a separate full-data mode.
- GitHub Actions configuration using the locked Python environment.
- Raw/checkpoint exclusions and an explicit public archive allowlist.
- MIT licensing for original code/documentation and separate third-party notices.
- A local handoff archive produced by `scripts/prepare_github_handoff.py`.

The archive clears historical notebook outputs in its copies; local historical
notebooks and datasets are retained. It contains no Git history and does not
publish anything.

## Owner and project-manager review before publication

1. Review Notebook 15 and verify that the interpretation matches each cohort,
   outcome and interval. Weak or uncertain associations are not proof of no
   relationship; descriptive context is not causal QB-fault attribution.
2. Confirm the code license, attribution, source-use terms, authorship and the
   publication/repository destination with the project manager.
3. On the real Git checkout, inspect the index, history and remote. This workspace
   cannot verify Git metadata. `.gitignore` does not remove files already tracked
   or previously committed. In particular, inspect `git ls-files data/raw
   data/staging data/snapshots`; these source-data paths should not be in the
   public commit. If they are already in history, resolve that before pushing.
4. Run `uv run --locked python scripts/run_checks.py` on the actual intended
   public checkout and observe its first hosted CI run after an approved push.
5. Freeze a reviewed commit and matching results before handing the findings
   to writing/marketing. Keep approved conclusions and limitations together.

## Writing-stage boundary

The next intellectual work is the analyst's understanding and interpretation,
then the article narrative and editorial review. A portfolio author should be
able to explain the measurement, exclusions, denominator choices, validation
failure, uncertainty and limits of the conclusion. Rewriting code can help with
that review; another round of models is not automatically needed.

Additional analyses should answer a specific unresolved question or correct a
demonstrated problem. The current sample does not support a clean 2023 assigned-CB
replication, causal QB-error allocation or a final ranking of true coverage ability.
