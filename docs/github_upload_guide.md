# First GitHub upload: Cornerback Paradox

These instructions prepare a clean repository from the handoff archive. Nothing
is uploaded until you run the final push yourself. Keep the repository private
pending your project manager's publication review. The main steps below assume
a new repository; use the existing-repository section if one already exists.

All terminal commands work in fish or Bash. Run commands one step at a time;
stop if a command reports an error. Do not type the code-block language label.
Replace `YOUR_USERNAME`, `YOUR NAME` and `YOUR_GITHUB_COMMIT_EMAIL` where shown.

## 1. Names and GitHub settings

| Setting | Use |
|---|---|
| Repository name | `cornerback-paradox` |
| Owner | Your GitHub account, unless the project manager requests an organization |
| Description | `Exploratory NFL analysis of coverage, target selection, and interception rates.` |
| Visibility | Private for now |
| Default branch | `main` |
| README, license, gitignore options on GitHub | Leave off; the archive already contains these files |
| Template / automatic code generation | None |

Do not rename the included folders or numbered notebooks during upload; their
paths are used by the code and README. The existing license is MIT for original
software/documentation; third-party sources retain their own terms.

## 2. What you upload

Upload the **extracted contents** of `reports/github_handoff.zip`, with the folder
structure preserved. Do not upload the ZIP itself as the repository's contents.

| Path at the repository root | Contents |
|---|---|
| `README.md` | Project overview, result chart, scope and setup |
| `LICENSE`, `THIRD_PARTY_NOTICES.md` | Code license and source attribution |
| `.gitignore` | Local data, environment and archive exclusions |
| `pyproject.toml`, `uv.lock`, `environment.yml` | Environment definitions; uv lock is the checked setup |
| `scripts/` | Preparation, analysis, plotting, validation and handoff code |
| `tests/` | Numerical and failure checks |
| `notebooks/` | Current Notebook 15 and earlier notebook code |
| `docs/` | Methods, reproduction instructions and historical checkpoints |
| `data/processed/numerical_study/` | Included aggregate results and manifests |
| `data/references/` | Study bibliography |
| `reports/figures/numerical_study/` | Seven PNG/SVG charts and the figure PDF |
| `.github/workflows/checks.yml` | Automated public-checkout tests |

The handoff builder clears older notebook outputs in the archive's copies and
keeps Notebook 15's chart previews. It leaves the original notebooks untouched.
Raw/staging/snapshot data, environments, Git history and review packets are absent.
The larger `reports/numerical_study.zip` is a local analyst package, not the source
repository archive; use `github_handoff.zip` for this procedure.

## 3. Make a clean local GitHub folder

Keep these two locations distinct:

- Research workspace: `/home/gavin/Projects/cornerback-paradox`
- Clean repository folder: `/home/gavin/Projects/cornerback-paradox-github`

First rebuild the handoff so it includes your latest reviewed files:

```fish
cd /home/gavin/Projects/cornerback-paradox
.venv/bin/python scripts/prepare_github_handoff.py
```

This packages the saved results; it does not refit changed numerical code. If
you have changed analysis logic, resolve its reproduction/fingerprint checks and
rebuild the relevant results before making the handoff.

For the first upload, create a **new** folder and extract there:

```fish
mkdir /home/gavin/Projects/cornerback-paradox-github
python3 -m zipfile -e /home/gavin/Projects/cornerback-paradox/reports/github_handoff.zip /home/gavin/Projects/cornerback-paradox-github
cd /home/gavin/Projects/cornerback-paradox-github
python3 scripts/check_public_results.py
```

If `mkdir` says the folder already exists, stop and choose an unused folder name
or follow the existing-repository section. Do not overwrite an unknown checkout.
The verification should report seven chart previews and 1,331 result rows for
this study checkpoint. It does not require the 8.7 GB research data workspace.

Optionally run all public-checkout tests using the environment already installed
in your original workspace:

```fish
/home/gavin/Projects/cornerback-paradox/.venv/bin/python scripts/run_checks.py
```

That command currently runs 128 tests. Ten source-data integration tests belong
to the separate full local workflow. A future fresh clone can instead use the
`uv sync --locked --python 3.12` setup documented in the README.

## 4. Sign in for Git pushes

Check that Git and GitHub CLI are installed:

```fish
git --version
gh --version
```

If `gh` is missing, use the [official GitHub CLI installation instructions](https://github.com/cli/cli#installation)
for your Linux distribution. You do not need GitHub Desktop for this method.

Sign in through the browser, including permission to upload the workflow file:

```fish
gh auth login --hostname github.com --git-protocol https --web --scopes workflow
gh auth setup-git --hostname github.com
gh auth status
```

Complete the browser/device-code prompts on your own computer. These commands
authenticate Git through GitHub CLI; do not put passwords or access tokens in
the project files or a remote URL. If an existing login lacks workflow permission,
use `gh auth refresh --hostname github.com --scopes workflow`.

See the official [login](https://cli.github.com/manual/gh_auth_login) and
[Git credential setup](https://cli.github.com/manual/gh_auth_setup-git) references.

## 5. Create the empty repository on GitHub

Open [github.com/new](https://github.com/new), choose the settings in Section 1,
and create the repository. Leave README, license and gitignore initialization
off because your local files already provide them. Do not start an automatic
code-generation task.

GitHub will show an empty repository setup page. Its HTTPS URL should resemble:

```text
https://github.com/YOUR_USERNAME/cornerback-paradox.git
```

Use the actual owner/name from that page. This is the destination for the remote
command below. If the name already exists, use the existing-repository section
instead of creating another repo or replacing its history.

Official reference: [creating a repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository).

## 6. Create the first local commit

Run this in the clean folder, not the original research workspace:

```fish
cd /home/gavin/Projects/cornerback-paradox-github
git init -b main
git config user.name
git config user.email
```

If either identity setting is blank or inappropriate for this project, set it
locally. Replace both placeholders before running:

```fish
git config user.name "YOUR NAME"
git config user.email "YOUR_GITHUB_COMMIT_EMAIL"
```

Use your verified GitHub email or your GitHub-provided no-reply address. Find it
in GitHub Settings → Emails; see [commit email setup](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/setting-your-commit-email-address).

Stage the extracted files and inspect the list:

```fish
git add .
git status --short
git diff --cached --stat
git ls-files data/raw data/staging data/snapshots .venv
```

The last command should print nothing. The other lists should show code,
documentation, aggregate results and figures. Hidden `.github` and `.gitignore`
files are included by Git; do not omit them. This clean handoff is only a few MB,
not the original data-heavy workspace.

Then commit:

```fish
git commit -m "Add Cornerback Paradox research draft"
```

`git add` stages files and `git commit` records them locally. Neither uploads
the project.

## 7. Connect and upload when you are ready

Replace `YOUR_USERNAME` with the actual repository owner:

```fish
git remote add origin https://github.com/YOUR_USERNAME/cornerback-paradox.git
git remote -v
```

Check that both displayed URLs point to the intended private repository. The
following command is the upload step:

```fish
git push -u origin main
```

This uploads the commit to the repository you created. `-u` remembers the branch
destination so later updates can use `git push`. Follow the [official local-code
upload instructions](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)
if your account or organization has additional authentication requirements.

## 8. Check the uploaded repository

On its GitHub page:

1. Confirm the visibility is Private and the branch is `main`.
2. Confirm `README.md` renders with its chart and setup instructions.
3. Open Notebook 15 and verify that its chart previews appear. The figure PDF
   and PNG files provide an alternative if notebook rendering is slow.
4. Open Actions → Public checkout checks. Wait for the first run to finish.
   The configured job installs the locked environment and runs the public tests
   and artifact verification. If it fails, inspect the failed step before release.
5. Confirm the MIT license and third-party notices are present.

Optional repository topics: `python`, `nfl`, `sports-analytics`, `statistics`,
`data-science`. Leave the website field blank until there is an approved article
or project page. Public visibility and any article/release announcement wait
for your project manager's review.

## 9. Later updates

For this initial workflow, the research workspace holds full data and ongoing
analysis; the clean GitHub folder holds the reviewed snapshot. Avoid independently
changing the same code in both folders.

For research changes, work in the original workspace, run the relevant checks
and rebuild affected results, then create a new handoff. Compare and copy the
approved changed files into the GitHub folder while preserving its `.git/`
directory. Do not copy raw data or replace Git history. The new archive itself
contains no `.git/` directory.

From the GitHub folder:

```fish
python3 scripts/check_public_results.py
git status --short
git diff
git add .
git diff --cached --stat
git commit -m "Clarify methods and research interpretation"
git push
```

Use a commit message describing the actual change. If there are no changes,
Git will say there is nothing to commit. Do not rerun `git init`, recreate the
repository or add `origin` again for ordinary updates.

## If the repository already exists

Keep its history. Do not follow the new-repository `git init`/`remote add` steps
and do not use `git push --force` to bypass conflicts.

After authenticating, clone the existing repository into an unused folder:

```fish
git clone https://github.com/YOUR_USERNAME/cornerback-paradox.git /home/gavin/Projects/cornerback-paradox-github
cd /home/gavin/Projects/cornerback-paradox-github
git status
git remote -v
git ls-files data/raw data/staging data/snapshots .venv
```

If source data are tracked, have the repository/history reviewed before pushing.
`.gitignore` does not remove files already tracked or erase old commits. For a
clean existing repository, compare and copy the reviewed handoff contents in,
preserve `.git/`, run the public checks, and commit/push the change normally.

## Common issues

| Message or symptom | Next step |
|---|---|
| `not a git repository` | Check `pwd`; use the clean repository folder and initialize it only for the new-repo path |
| `Author identity unknown` | Set this repository's `user.name` and verified/no-reply `user.email` |
| `remote origin already exists` | Inspect `git remote -v`; do not add another remote blindly |
| `Repository not found` | Check the exact owner/name, whether the repo exists, and `gh auth status` |
| Workflow permission refusal | Refresh the `workflow` scope, then retry the ordinary push |
| Rejected push / remote contains work | Stop and reconcile the existing repo; do not force-push |
| A file is too large / upload approaches GB | Stop: verify that you extracted the clean handoff rather than staging the original workspace |
| Public check reports a fingerprint mismatch | Resolve the changed result/code and rebuild the appropriate handoff; do not edit hashes to silence it |

This guide does not upload anything automatically. The local archive, Git commit,
private GitHub upload, public release and article submission are separate steps.
