# Where these checks fit

This comparison covers documented workflows in selected public repositories. It does not establish novelty across all projects or benchmark the alternatives. Implementations, examples and tests here were written independently. No third-party skill code was imported.

## Task recovery

[Task Ledger](https://github.com/rolottr/anthropic-task-ledger-workflow-skill/blob/main/skills/anthropic-task-ledger-workflow/SKILL.md) describes resumable engineering tasks with review gates. [Verification Audit](https://github.com/carlitose/agent-skills/blob/main/verification-audit/SKILL.md) also uses hash references and partial checkpoints. The narrower problem here is resuming arbitrary file outputs without a ticket system. [Tests](../skills/ai-task-recovery-progress-verifier/tests/test_cli.py) show that a lost verified output stays out of the retry queue and source drift blocks dependent work. No automatic external receipt validation.

## File organization

[SmartFileOrganizer](https://github.com/surrealier/SmartFileOrganizer) proposes content-based names and rollback maps. This tool uses extension grouping or manually reviewed destinations and checks every target before copying. [Tests](../skills/smart-file-organizer-integrity-checker/tests/test_cli.py) distinguish a preexisting match from a file created by this run, preserve partial files and block case collisions. It does not choose semantic categories or restore metadata.

## CSV audits

[Tie-Out](https://github.com/Chris-LongZeyan/tie-out) supports keyed comparisons and tolerances. The exact multiset approach here allows legitimate duplicate records and verifies the output of a specific left lookup join. [Tests](../skills/csv-data-reconciliation-audit/tests/test_cli.py) cover duplicate counts, raw text keys and blank-versus-zero changes. Tolerance, workbook structure and arbitrary transformations are outside scope.

## Deadline changes

[Document to Action Items](https://github.com/ZileiC/agent-skills-for-students/blob/main/skills/ops/document-to-action-items/SKILL.md) extracts cited obligations. [Amendment History](https://github.com/anthropics/claude-for-legal/blob/main/commercial-legal/skills/amendment-history/SKILL.md) traces provisions across versions. This checker compares two manually indexed snapshots. [Tests](../skills/document-deadline-change-tracker/tests/test_cli.py) require a declared replacement and reject a bad locator, impossible date or missing zone. It cannot establish which version governs.

## Research evidence

[Evidence Ledger](https://github.com/wanshuiyin/Anti-Autoresearch/blob/main/skills/evidence-ledger/SKILL.md) structures claims for broader integrity audits. [Claims Verifier](https://github.com/SkillMedev/skills/blob/main/skills/claims-verifier/SKILL.md) follows citation chains. Here the narrow question is whether a recorded assessment still points at the reviewed edition and page. [Tests](../skills/research-claim-evidence-tracker/tests/test_cli.py) suspend judgments after file drift and keep an exact citation unassessed without a review. Semantic validity remains a human decision.

## Distribution choices

The [Agent Skills specification](https://agentskills.io/specification) requires SKILL.md with a matching name and description. Scripts, assets, references, license metadata and version metadata are optional. We include them for reproducible checks. The Codex interface file supplies display names and example prompts. Tests and the standalone license travel with each folder.

[Matt Pocock’s collection](https://github.com/mattpocock/skills) documents marketplace and individual installation and publishes [versioned release notes](https://github.com/mattpocock/skills/releases). [Tie-Out](https://github.com/Chris-LongZeyan/tie-out) separates its installable skill from repository tests. [Anthropic's collection](https://github.com/anthropics/skills) describes per-skill licensing. We keep tests inside each ZIP so a single download can be checked independently. This repository does not bundle a marketplace plugin.

GitHub's [community guidance](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions), [issue templates](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository), [Python CI guide](https://docs.github.com/en/actions/tutorials/build-and-test-code/python), [topics](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/classifying-your-repository-with-topics) and [release procedure](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository) inform the maintenance files. These are distribution choices, separate from the minimum skill format.
