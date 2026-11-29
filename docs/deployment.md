# Deployment guide

## Local development

Use the commands in the root README. SQLite is created at `apps/api/archsentinel.db` when the API starts. Run Alembic from `apps/api` for managed schema upgrades.

## Containers

`docker compose up --build` starts PostgreSQL 17, the API, a bounded placeholder worker, and an Nginx-served frontend. Replace the demo database password, restrict CORS, terminate TLS, and run Alembic migrations before any shared deployment.

## Production checklist

- External authentication and repository-level authorization.
- Managed secret storage and rotation.
- Network egress policy for provider endpoints.
- Job CPU, memory, duration, and repository-size quotas.
- Read-only repository mounts or isolated clone volumes.
- Audit logs for ingestion, provider submission, approvals, and GitHub publication.
- Backups for evidence, ADRs, and experiment configurations.

