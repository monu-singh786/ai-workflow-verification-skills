# ai-task-recovery-progress-verifier · 0.1.0-rc.1

## Install one skill

Use Python 3.10 or later. No package installs are needed. Inspect the archive and compare its SHA-256 with the trusted release checksum. Extract to a new folder. Keep the entire `ai-task-recovery-progress-verifier` directory together. Test from that directory before installation.

```sh
python3 -B -m unittest discover -s tests -v
cd assets
python3 -B ../scripts/check.py verify example.json
```

The extract matches, render is pending, and send needs manual reconciliation. Exit 1. The example uses only synthetic inputs.

Copy the whole skill directory under your client's skill root only if the name is unused. Codex documents `~/.agents/skills` for user skills. Some installations use `~/.codex/skills`. Use one root. Start a fresh turn and select `$ai-task-recovery-progress-verifier`. If missing, restart the client and check that SKILL.md is directly inside the named directory.

## Use and troubleshoot

If a verified stage becomes uncertain, inspect blocked_by first. Restore an accepted snapshot or validate a fresh version separately. Never replace the baseline just to clear an alert. Exit 2 means the check failed. Verify paths, encoding and required fields against [the example](../assets/example.json). The [workflow](../SKILL.md) explains how to interpret the report.

## Privacy and limits

Use a dedicated, trusted folder containing only approved files. Review every path before running a supplied plan. Paths are relative to the current data folder. No parent traversal, absolute paths or symlinks. Use small, stable local snapshots. The script has no network or telemetry and reads only named files. Results can reveal names, content or hashes. Do not send sensitive inputs or outputs to hosted agents or public issue trackers. Report security concerns privately to the distributor. Preserve [the MIT notice](../LICENSE) when redistributing.
