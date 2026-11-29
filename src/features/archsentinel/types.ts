export type Repository = {
  id: number
  name: string
  path: string
  default_branch: string
  analyzed_commit: string
  status: string
  is_fixture: boolean
  analyzed_at: string
}

export type GraphNode = {
  id: string
  kind: string
  label: string
  source_path: string | null
  line_start: number | null
  line_end: number | null
  extraction_method: string
  metadata: Record<string, unknown>
}

export type GraphEdge = {
  id: string
  source: string
  target: string
  relationship: string
  evidence_path: string
  line_start: number | null
  extraction_method: string
}

export type Finding = {
  id: string
  rule_id: string
  title: string
  severity: 'critical' | 'high' | 'medium' | 'low'
  verification: string
  summary: string
  commit_from: string
  commit_to: string
  evidence_json: Array<Record<string, unknown>>
  affected_nodes: string[]
  created_at: string
}

export type ADR = {
  id: number
  number: string
  title: string
  status: 'draft' | 'proposed' | 'accepted' | 'superseded' | 'rejected'
  context: string
  problem: string
  alternatives: string[]
  decision: string
  tradeoffs: string
  consequences: string
  evidence: Array<Record<string, unknown>>
  validation_approach: string
  ai_generated: boolean
  updated_at: string
}

export type BenchmarkRun = {
  id: string
  name: string
  provider: string
  model_id: string
  strategy: string
  status: string
  is_fixture: boolean
  completed_cases: number
  total_cases: number
  precision: number | null
  recall: number | null
  f1: number | null
  citation_validity: number | null
  structured_compliance: number | null
  latency_ms: number | null
  tokens: number | null
  estimated_cost_usd: number | null
  results_json: Array<Record<string, unknown>>
  configuration_json: Record<string, unknown>
  budget_usd: number
  max_requests: number
  output_token_limit: number
  spent_cost_usd: number
  error_message: string | null
  executed_at: string
  updated_at: string
}

export type BenchmarkEvaluation = {
  id: string
  run_id: string
  case_id: string
  category: string
  model_id: string
  strategy: 'direct' | 'evidence_grounded'
  status: string
  request_index: number
  input_tokens: number | null
  cached_input_tokens: number | null
  output_tokens: number | null
  latency_ms: number | null
  cost_usd: number | null
  cost_kind: string | null
  response_json: {
    final?: {
      findings?: Array<{
        finding_type: string
        title: string
        severity: string
        summary: string
        confidence: number
        citations: Array<{ path: string; line_start: number | null; line_end: number | null }>
      }>
      recommendations?: string[]
      evidence_references?: Array<{ path: string; line_start: number | null; line_end: number | null }>
      limitations?: string[]
      requires_human_review?: boolean
    }
  } | null
  metrics_json: Record<string, number | boolean>
  error_json: Record<string, unknown> | null
  started_at: string | null
  completed_at: string | null
}

export type BenchmarkConfig = {
  provider: string
  configured: boolean
  base_url: string
  models: Array<{ id: string; display_name: string }>
  strategies: Array<'direct' | 'evidence_grounded'>
  dataset: {
    name: string
    version: string
    cases: Array<{ id: string; category: string; difficulty: string }>
  }
  defaults: {
    budget_usd: number
    max_requests: number
    output_token_limit: number
    smoke_case_ids: string[]
  }
  pricing: { currency: string; effective_date: string; retrieved_date: string; source: string }
  notice: string
}

export type BenchmarkPlan = {
  model_ids: string[]
  strategies: Array<'direct' | 'evidence_grounded'>
  case_ids: string[]
  budget_usd: number
  max_requests: number
  output_token_limit: number
}

export type BenchmarkPreflight = {
  request_count: number
  maximum_estimated_cost_usd: number
  pricing_period: string
  pricing_effective_date: string
  budget_usd: number
  within_budget: boolean
  within_request_limit: boolean
  provider_configured: boolean
}

export type BenchmarkRunDetail = {
  run: BenchmarkRun
  progress: { completed: number; failed: number; pending: number; running: number; total: number }
  evaluations: BenchmarkEvaluation[]
}

export type ChangeSet = {
  repository: string
  from_commit: string
  to_commit: string
  modified_files: Array<{ path: string; status: string; module: string }>
  added_dependencies: Array<{ source: string; target: string; evidence: string }>
  removed_dependencies: Array<{ source: string; target: string; evidence: string }>
  findings: Finding[]
  ai_suggestions: Array<Record<string, unknown>>
  notice: string
}

export type Review = {
  id: number
  number: number
  title: string
  author: string
  status: string
  source: string
  changed_files: Array<{ path: string; additions: number; deletions: number }>
  finding_ids: string[]
  test_results: Array<{ name: string; status: string; duration_ms: number }>
  summary: string
  created_at: string
  publication_status: string
}

