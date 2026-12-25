# research-claim-evidence-tracker · 0.1.0-rc.1

## Install one skill

Use Python 3.10 or later. No package installs are needed. Inspect the archive and compare its SHA-256 with the trusted release checksum. Extract to a new folder. Keep the entire `research-claim-evidence-tracker` directory together. Test from that directory before installation.

```sh
python3 -B -m unittest discover -s tests -v
cd assets
python3 -B ../scripts/check.py example.json
```

C1 retains a human judgment. C2 has the same valid citation but no assessed support. Exit 1. The example uses only synthetic inputs.

Copy the whole skill directory under your client's skill root only if the name is unused. Codex documents `~/.agents/skills` for user skills. Some installations use `~/.codex/skills`. Use one root. Start a fresh turn and select `$research-claim-evidence-tracker`. If missing, restart the client and check that SKILL.md is directly inside the named directory.

## Use and troubleshoot

If a quote disappears, verify edition, page breaks, punctuation and extraction errors. Do not change a digest to restore a decision. Reassess against the new source. Exit 2 means the check failed. Verify paths, encoding and required fields against [the example](../assets/example.json). The [workflow](../SKILL.md) explains how to interpret the report.

## Privacy and limits

Use a dedicated, trusted folder containing only approved files. Review every path before running a supplied plan. Paths are relative to the current data folder. No parent traversal, absolute paths or symlinks. Use small, stable local snapshots. The script has no network or telemetry and reads only named files. Results can reveal names, content or hashes. Do not send sensitive inputs or outputs to hosted agents or public issue trackers. Report security concerns privately to the distributor. Preserve [the MIT notice](../LICENSE) when redistributing.
