# tools/: helper scripts

One job: scripts people and assistants run by hand or from the git hooks. Nothing here ships in the app.
These are process files: change them only on a `process` issue.

| Script | What it does |
| --- | --- |
| `scan.sh` | The local scan for secrets and personal words; runs `project-scan.sh` too |
| `project-scan.sh` | Runs `check_rules.py` and `check_links.py` |
| `check_rules.py` | The core rules a script can check: personal details, banned files, commit authors |
| `check_links.py` | Every relative link in the Markdown files points at a file that exists |
| `hooks/` | `pre-commit` and `pre-push` (`git config core.hooksPath tools/hooks`) |
| `release_image.py` | Builds the release images for a tag |
| `demo_data.py` | A demo collection to click around in |
| `make_diagrams.py`, `make_logo.py` | Draw the architecture diagrams and the logo and icons |
| `setup-labels.sh` | Creates the GitHub labels from `.github/labels.yml` |
