# LLM evaluation methodology

The benchmark dataset contains 15 curated cases across API compatibility, architecture drift, dependency violations, reliability/failure recovery, and architecture decision quality. Model inputs live in `benchmarks/datasets`; expected findings and reference answers are kept separately in `benchmarks/reference_answers` and are never included in provider prompts.

## Strategies

1. **Direct prompt** — question and minimal scenario only.
2. **Evidence-grounded analysis** — the same question plus bounded source excerpts, extracted dependencies, OpenAPI evidence, test records, and ADR material.

The same case and rubric must be used for every model/strategy comparison. Model identifiers and prompt versions must be persisted; silent model substitution is prohibited.

## Metrics

- Precision = true positives / predicted findings.
- Recall = true positives / expected findings.
- F1 = harmonic mean of precision and recall.
- Citation validity = unique cited evidence identifiers present in the supplied evidence / unique citations.
- Unsupported-claim rate = predicted finding labels absent from the hidden reference set / predicted finding labels.
- Structured compliance = valid outputs / completed outputs.
- Latency, tokens, and cost use provider responses. Cost is reported only when verified pricing is configured.

Every aggregate displays completed/total cases. No aggregate is valid for zero completed cases. Subjective ADR scoring requires a declared rubric and human review; the evaluated model cannot be its only judge.

The shipped `fixture-structured-001` run measures three deterministic API cases with zero provider tokens and zero cost. It is a test of persistence, metric calculation, and reporting—not a claim about an LLM.

## DeepSeek execution controls

The DeepSeek adapter uses asynchronous Chat Completions with JSON Output, Pydantic validation, bounded retries, exponential backoff, timeout reporting, and `reasoning_effort=none`. The application never persists or displays `reasoning_content`. Only the validated final JSON answer is graded.

The local pricing catalog is versioned independently of the adapter. Preflight uses the configured peak cache-miss input rate and maximum output rate, making the estimate intentionally conservative. Recorded cost uses provider-reported prompt, cached prompt, and completion tokens together with the catalog version active for the run. It is labeled as calculated cost rather than a provider invoice.

Before each request the runner checks the remaining hard budget against a conservative maximum cost for that request. Runs persist one row per case/model/strategy, so completed work survives interruption and retryable failures can be resumed without repeating successful calls.

## Citation verification and human review

Grounded prompts include only evidence paths listed for that case. Submitted citations are resolved under the analyzed fixture repository, reject traversal and symlinks, and validate line ranges against both the real file and the supplied excerpt. Architecture-decision cases and model-marked uncertain results carry a human-review flag; deterministic label matching is never presented as a substitute for expert judgment.

