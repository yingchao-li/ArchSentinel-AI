# Database schema

```mermaid
erDiagram
  REPOSITORIES ||--o{ EVIDENCE_NODES : contains
  REPOSITORIES ||--o{ EVIDENCE_EDGES : owns
  REPOSITORIES ||--o{ FINDINGS : produces
  REPOSITORIES ||--o{ PULL_REQUEST_REVIEWS : reviews
  EVIDENCE_NODES ||--o{ EVIDENCE_EDGES : source
  EVIDENCE_NODES ||--o{ EVIDENCE_EDGES : target
  REPOSITORIES { int id PK string name string analyzed_commit boolean is_fixture datetime analyzed_at }
  EVIDENCE_NODES { string id PK int repository_id FK string kind string source_path int line_start string extraction_method json metadata_json }
  EVIDENCE_EDGES { string id PK int repository_id FK string source_id FK string target_id FK string relationship string evidence_path int line_start }
  FINDINGS { string id PK int repository_id FK string rule_id string verification json evidence_json json affected_nodes }
  ADRS { int id PK string number string status text decision json evidence boolean ai_generated }
  BENCHMARK_RUNS { string id PK string provider string model_id string strategy int completed_cases float precision float recall float f1 boolean is_fixture }
  PULL_REQUEST_REVIEWS { int id PK int repository_id FK int number string source json changed_files json finding_ids json test_results }
```

Stable node identifiers are SHA-1-derived from category and canonical evidence value; SHA-1 is used only for compact identity, never for security. Edges retain source path, line where available, and extraction method.

