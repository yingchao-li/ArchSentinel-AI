# ArchSentinel AI

**Enterprise Software Architecture Intelligence & AI Decision Evaluation Platform**

ArchSentinel turns repository structure, API contracts, test results, and architecture records into traceable engineering evidence. The implemented MVP ships a synthetic ForgeCommerce fixture so its three flagship scenarios are reproducible without credentials or paid AI calls.

> This is an independent portfolio project. It is not affiliated with or endorsed by Siemens AG. The bundled ForgeCommerce repository is synthetic and is labeled as a fixture throughout the product.

## Verified product slice

- Premium light-only React 19 workbench based on the MIT-licensed `satnaing/shadcn-admin` layout and components.
- FastAPI + SQLAlchemy 2 API with SQLite zero-config mode and PostgreSQL Docker Compose mode.
- Python AST and TypeScript/JavaScript static import/symbol extraction; imported repository scripts are never executed.
- Persistent evidence nodes and edges with source path, line, extraction method, and analyzed revision.
- Interactive React Flow architecture graph with auto-layout, search, filtering, node inspection, and Monaco source evidence.
- Deterministic OpenAPI compatibility checks and configurable module-boundary evidence.
- Change Intelligence with Monaco side-by-side OpenAPI diff and strict separation of verified findings from empty AI suggestions.
- Benchmark Lab with a 15-case dataset, a clearly labeled deterministic fixture run, and an opt-in DeepSeek experiment runner. Metrics are calculated from persisted evaluations, never randomized.
- Editable ADR workflow with status, alternatives, trade-offs, consequences, evidence, and validation approach.
- Local PR review fixture with changed files, linked findings, failed-test evidence, and disabled publication.
- Markdown and JSON architecture report export.
- Backend unit/API tests and Playwright critical-path coverage.

## Quick start

Prerequisites: Node 24+, npm 11+, and Python 3.13 (3.12+ supported).

```bash
npm install
python3.13 -m venv .venv
.venv/bin/pip install -e 'apps/api[dev]'
```

Start the API and web app in separate terminals:

```bash
npm run dev:api
npm run dev
```

Open [http://localhost:5173](http://localhost:5173). FastAPI documentation is available at [http://localhost:8000/docs](http://localhost:8000/docs).

## Verification

```bash
cd apps/api && ../../.venv/bin/pytest -q
cd apps/api && ../../.venv/bin/ruff check archsentinel tests
npm run build
npx playwright install chromium
npm run test:e2e
```

## DeepSeek benchmark configuration

ArchSentinel uses DeepSeek's OpenAI-compatible Chat Completions API at `https://api.deepseek.com`. The supported experiment profiles are loaded from the versioned pricing catalog and currently use `deepseek-flash` and `deepseek-v4-pro`.

Keep the credential in the backend environment only:

```bash
export DEEPSEEK_API_KEY='your-key'
# Optional overrides:
export DEEPSEEK_BASE_URL='https://api.deepseek.com'
export ARCHSENTINEL_DEEPSEEK_TIMEOUT_SECONDS='90'
export ARCHSENTINEL_DEEPSEEK_MAX_RETRIES='2'
```

Never put the key in `VITE_*`, React source, a tracked Python file, or an exported report. `deepseekapi.py`, `.env`, and `*.secret` are ignored as an additional safety measure, but `DEEPSEEK_API_KEY` is the supported configuration path.

Starting the application does not call DeepSeek. The Benchmark Lab first performs a free local preflight using conservative peak pricing. A paid run starts only after the user confirms the dialog; the backend additionally requires the literal confirmation token and enforces:

- a maximum USD budget (default `$2`);
- a maximum request count (default `60`);
- a per-request output limit (default `1,200` tokens);
- a hard stop before the next request could exceed the remaining budget.

Run the two-case smoke test before the full `15 scenarios × 2 models × 2 strategies = 60 evaluations` matrix. Interrupted or retryable evaluations can be resumed from the persisted run. Provider reasoning traces are discarded; only validated final JSON, token usage, latency, calculated cost, grading metrics, and sanitized errors are stored.

Pricing is not embedded in the adapter. Update [`config/deepseek-pricing.json`](config/deepseek-pricing.json) from the official DeepSeek pricing page before a paid experiment and retain its effective/retrieval dates.

### Static result export

After a completed non-fixture run, generate the public-safe artifacts:

```bash
PYTHONPATH=apps/api .venv/bin/python apps/api/scripts/export_benchmark.py \
  --run-id deepseek-YYYYMMDDHHMMSS-xxxxxxxx \
  --output benchmark-export

cd sites/archsentinel-showcase
PATH="/opt/homebrew/opt/node@22/bin:$PATH" \
  node scripts/import-benchmark.mjs ../../benchmark-export
```

The export contains `benchmark-results.json`, `benchmark-summary.json`, and a self-contained English `benchmark-report.html`. The portfolio importer rejects fixture, incomplete, and empty runs. Artifacts contain the synthetic benchmark's final structured answers, but never credentials, private reasoning, or unrelated source code.

## Docker Compose

```bash
docker compose up --build
```

The web UI is exposed at `http://localhost:8080`, the API at `http://localhost:8000`, and data is stored in PostgreSQL. The worker is deliberately minimal: remote AI and untrusted test execution are not queued in this MVP.

## Repository ingestion

`POST /api/v1/repositories/analyze` accepts a directory inside the configured workspace. Static ingestion:

1. resolves and validates the requested path;
2. rejects traversal outside the workspace and skips symlinks;
3. enforces a source-file limit;
4. ignores `.git`, `node_modules`, virtual environments, and build output;
5. parses supported source files without importing or executing them.

To import a real ForgeCommerce checkout later, place it under the configured workspace and call the analyze endpoint with its directory. The current generic import persists file/symbol evidence; the richer fixture seeding path additionally provides configured boundaries, OpenAPI snapshots, and controlled scenarios.

## Trust model

Verified findings come from static parsing, API structural comparison, configured rules, or ingested test evidence. AI recommendations have a separate status. Only the selected synthetic benchmark evidence is sent to DeepSeek after explicit paid-run confirmation. No paid API call is automatic, credentials never reach the frontend, and no GitHub comment is published by the workflow.

## Documentation

- [Architecture overview](docs/architecture/overview.md)
- [Database schema](docs/architecture/database-schema.md)
- [Evaluation methodology](docs/evaluation/methodology.md)
- [Threat model](docs/threat-model.md)
- [Deployment guide](docs/deployment.md)
- [Known limitations](docs/known-limitations.md)
- [Template decision](docs/adr/0001-adopt-shadcn-admin.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)

## License

Project-specific code is supplied for portfolio and evaluation use. The retained upstream `LICENSE` is the MIT license for the reused shadcn-admin foundation. See `THIRD_PARTY_NOTICES.md` for attribution.
