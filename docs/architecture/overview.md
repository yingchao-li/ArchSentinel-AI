# Architecture overview

ArchSentinel is a modular monolith with a React workbench, FastAPI application, optional bounded worker, and relational evidence store. This keeps the demo reproducible while maintaining clear domain seams.

## C4 context

```mermaid
C4Context
  title ArchSentinel system context
  Person(engineer, "Software engineer", "Reviews architecture evidence and decisions")
  System(archsentinel, "ArchSentinel AI", "Extracts architecture evidence and evaluates changes")
  System_Ext(repository, "Git repository", "Python, TypeScript, JavaScript, OpenAPI and ADR content")
  System_Ext(llm, "Optional LLM providers", "Explicitly configured; disabled by default")
  System_Ext(github, "Optional GitHub API", "Read-only by default; publication requires user action")
  Rel(engineer, archsentinel, "Explores, reviews, approves and exports")
  Rel(archsentinel, repository, "Reads static content and Git metadata")
  Rel(archsentinel, llm, "Sends approved evidence only")
  Rel(archsentinel, github, "Reads PR metadata / prepares drafts")
```

## C4 container

```mermaid
C4Container
  Person(engineer, "Engineer")
  Container(web, "Web workbench", "React, TypeScript, Vite", "Eight functional work areas")
  Container(api, "API", "FastAPI, SQLAlchemy", "Ingestion, evidence, rules, ADRs, reports")
  Container(worker, "Worker", "Python", "Reserved for bounded explicit long-running jobs")
  ContainerDb(db, "Evidence store", "PostgreSQL / SQLite", "Repositories, graph, findings, runs, ADRs, reviews")
  Rel(engineer, web, "HTTPS")
  Rel(web, api, "JSON/HTTP")
  Rel(api, db, "SQL")
  Rel(worker, db, "SQL")
```

## Component boundaries

```mermaid
flowchart LR
  ingest[Repository ingestion] --> parse[Source intelligence]
  parse --> graph[Evidence graph]
  graph --> rules[Rule engine]
  graph --> impact[Change impact]
  rules --> reviews[PR review]
  graph --> adr[ADR studio]
  graph --> eval[Evaluation framework]
  rules --> reports[Reports]
  eval --> reports
```

The current vertical slice implements parsing, graph persistence, OpenAPI comparison, dependency evidence, change impact records, evaluation metrics, ADR persistence, local PR review, and exports. Provider adapters and authenticated GitHub writes are intentionally not active.

## Ingestion flow

```mermaid
sequenceDiagram
  actor User
  participant API
  participant Guard as Path & size guard
  participant Parser as Static parser
  participant DB as Evidence store
  User->>API: Analyze workspace path
  API->>Guard: Resolve and validate path
  Guard->>Parser: Approved source files only
  Parser->>Parser: AST/import/symbol extraction
  Parser->>DB: Nodes, edges, provenance
  DB-->>API: Persisted graph
  API-->>User: Repository record
```

