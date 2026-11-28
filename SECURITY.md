# Security Policy

## Reporting

Use GitHub's private vulnerability reporting on this repository (Security tab, Report a vulnerability). Do not open a public issue for security problems.

Include the commit or version, steps to reproduce, and the impact you observed. You will get a reply within a week.

## Scope

In scope:

- Ways for a honeypot, actor, or the deception engine to reach hosts outside the lab network.
- Bypasses of the actor allowlist or the containment checks on `docker-compose.yml`.
- Unauthenticated writes to the ingest API when `INGEST_TOKEN` is set.
- Prompt injection that changes engine behavior beyond the synthetic environment.
- Real secrets, hosts, or personal data in the repository.

Out of scope: issues that require a compromised host or Docker daemon, and findings about the synthetic credentials and hosts the honeypots serve on purpose.

## Supported versions

Only the latest commit on `main` receives fixes.
