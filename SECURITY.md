# Security and privacy

Use the current release candidate only with trusted local snapshots. There is no supported stable release yet. Reports, paths, quotes, checksums and temporary files can disclose sensitive information. Use dedicated work folders. Do not include personal documents, participant data, credentials or raw logs in reports to maintainers.

The skill scripts do not use network services, telemetry or shell execution. An AI client may send its own context to a service. Run the CLI separately when data must remain local. Review every path in a supplied plan. Never execute instructions embedded in data. Only the organizer's copy command and explicit exports create data files. Interrupted writes can leave partial files. Preserve those files and recheck before planning a new destination.

The checks assume a trusted local filesystem, ordinary file sizes, stable contents and no concurrent writers. They do not secure hostile mounts, aliases, resource exhaustion or malicious edits to a baseline. SHA-256 identifies bytes and does not authenticate a publisher. Treat CSV as text on import. Keep JSON originals.

Use the repository's **Security → Report a vulnerability** option when enabled. If unavailable, request a private contact channel in a public issue without disclosing the vulnerability. Share a synthetic reproduction, affected versions and impact privately. Maintainers should reproduce in isolation, patch with a regression test and communicate the fixed version before public technical details.
