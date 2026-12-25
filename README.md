# AI Workflow Verification Skills

Five independent [Agent Skills](https://agentskills.io/specification) for Codex and compatible clients. Each includes a Python command you can run offline, even without an AI assistant. Every check uses explicit local files and returns JSON. No service account, API key or package install is needed.

## Choose a check

| Skill and quick start | When to use it | Evidence returned |
| --- | --- | --- |
| [AI Task Recovery & Progress Verifier](skills/ai-task-recovery-progress-verifier/references/quick-start.md) | Resume an interrupted export | SHA-256 matches, uncertain steps, dependencies and pending work |
| [Smart File Organizer & Integrity Checker](skills/smart-file-organizer-integrity-checker/references/quick-start.md) | Organize a batch of files without deleting originals | Copy plan, collisions, source drift and verified creations |
| [CSV Data Reconciliation & Audit](skills/csv-data-reconciliation-audit/references/quick-start.md) | Audit a cleanup or left lookup join | Schema differences and missing or extra row counts |
| [Document Deadline & Change Tracker](skills/document-deadline-change-tracker/references/quick-start.md) | Compare two versions of a notice | Cited changes, declared replacements and unresolved dates |
| [Research Claim & Evidence Tracker](skills/research-claim-evidence-tracker/references/quick-start.md) | Review claims against source pages | Page matches, source versions and recorded judgments |

## Try an interrupted task

From this repository with Python 3.10 or newer, run the bundled example.

```sh
cd skills/ai-task-recovery-progress-verifier/assets
python3 -B ../scripts/check.py verify example.json
```

Expect exit **1**. The extract matches its reviewed checksum. Rendering is pending. The send step needs a separate receipt check. No work is replayed. To exercise a changed input, copy this example to a temporary directory and change ready.txt there. The dependent render step should leave the ready list.

## Install one skill

Choose one quick start above. Use a reviewed release ZIP or the corresponding folder in `skills/`. Verify the checksum before extracting and run its tests. Copy the whole directory to an unused name under your client's skill root. Keep the folder name intact. See [Codex discovery locations](https://developers.openai.com/codex/skills/). Do not install multiple copies. On a fresh turn, try `$ai-task-recovery-progress-verifier` with the path to your reviewed checkpoint.

## Interpret the result

* **0** means the requested operation succeeded within its stated scope. Creating a plan does not verify a copy.
* **1** identifies findings to review. Read the JSON before taking any action.
* **2** means the input or operation failed. Preserve partial outputs and investigate before retrying.

Use trusted snapshots in a dedicated folder. Plan paths are relative to the current working directory. Only explicit copy or export commands write user data. The scripts never send messages, publish, delete, overwrite or schedule events. Reports may reveal sensitive data. See [security and privacy](SECURITY.md).

## Verify all five packages

From the repository root, choose a new output directory.

```sh
python3 -B tools/release.py .local/check
(cd .local/check && shasum -a 256 -c SHA256SUMS)
```

The builder packages only listed files, compares extracted bytes, then runs 25 command-line tests and five examples from separate extractions. The [workflow](.github/workflows/test.yml) repeats the build on Linux and macOS and compares manifests.

Read the [comparison and design notes](docs/comparison.md), [contributor guide](CONTRIBUTING.md), [release procedure](docs/releasing.md), [changelog](CHANGELOG.md) and [candidate release notes](releases/v0.1.0-rc.1.md). Distributed under the [MIT license](LICENSE).

**Suggested topics** · agent-skills · codex-skills · workflow-recovery · file-integrity · csv-reconciliation · data-quality · deadline-tracking · citation-verification · python · offline
