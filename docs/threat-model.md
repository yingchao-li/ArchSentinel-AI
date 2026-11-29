# Threat model

| Asset | Threat | Implemented control | Residual limitation |
|---|---|---|---|
| Host filesystem | Path traversal / symlink escape | Canonical path validation, workspace confinement, symlink skip | Per-tenant isolation is not implemented |
| Host execution | Malicious repository scripts | Static parsing only; no imports or repository commands | Explicit isolated test runner is future work |
| Source confidentiality | Unapproved provider disclosure | No remote provider active; AI area starts empty | Provider consent policy must precede integration |
| Credentials | Token leakage | No credentials in fixtures, logs, or `.env.example` | Production secret manager is deployment-specific |
| GitHub repositories | Unwanted writes | Local fixture only; publish action disabled | OAuth/read-only integration is future work |
| Resource availability | Very large repositories | Source-file and display-size limits | CPU/time isolation needs a production job runner |
| Evidence integrity | Hallucinated relationships | Deterministic parsers, extraction method and path on every edge | JS parser is intentionally conservative |

Authentication and authorization are required before exposing non-demo functionality to multiple users. The local MVP is a single-user development deployment.

