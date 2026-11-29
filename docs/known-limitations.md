# Known limitations

- The generic ingestion endpoint persists file and symbol evidence; richer module edges, Git commit history, OpenAPI snapshots, and rules are currently demonstrated through the bundled controlled fixture.
- TypeScript/JavaScript extraction is conservative static import/export parsing, not the full TypeScript Compiler API.
- DeepSeek execution is implemented but remains opt-in. Until an explicitly authorized paid run is completed, the visible historical result is fixture-labeled and deterministic and no real model comparison is claimed.
- GitHub integration is a local PR fixture; authentication, retrieval, and publication are not active.
- The worker is a bounded deployment seam, not yet a persistent queue implementation.
- PDF export is not implemented; Markdown and JSON exports are verified.
- Authentication is not implemented for the single-user local demo. It is required for shared deployment.
- The benchmark has 15 curated cases, not the eventual 50-case target.
- The current runner executes sequentially for conservative budgeting and recoverability; it is not a distributed high-throughput job system.
- Deterministic finding-label grading cannot fully judge architecture-decision quality. ADR cases and uncertain answers require human review.

