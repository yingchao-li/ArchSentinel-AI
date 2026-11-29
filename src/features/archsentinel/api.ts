import axios from 'axios'
import type {
  ADR,
  BenchmarkConfig,
  BenchmarkPlan,
  BenchmarkPreflight,
  BenchmarkRun,
  BenchmarkRunDetail,
  ChangeSet,
  Finding,
  GraphEdge,
  GraphNode,
  Repository,
  Review,
} from './types'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api/v1',
  timeout: 10_000,
})

export const queries = {
  overview: async () => (await api.get('/overview')).data,
  repositories: async (): Promise<Repository[]> => (await api.get('/repositories')).data,
  graph: async (repositoryId: number): Promise<{ nodes: GraphNode[]; edges: GraphEdge[] }> =>
    (await api.get(`/repositories/${repositoryId}/graph`)).data,
  changes: async (repositoryId: number): Promise<ChangeSet> => (await api.get(`/repositories/${repositoryId}/changes`)).data,
  source: async (repositoryId: number, path: string): Promise<{ path: string; content: string }> =>
    (await api.get(`/repositories/${repositoryId}/source`, { params: { path } })).data,
  findings: async (): Promise<Finding[]> => (await api.get('/findings')).data,
  benchmarks: async (): Promise<BenchmarkRun[]> => (await api.get('/benchmarks/runs')).data,
  benchmarkDataset: async () => (await api.get('/benchmarks/dataset')).data,
  benchmarkConfig: async (): Promise<BenchmarkConfig> => (await api.get('/benchmarks/config')).data,
  benchmarkRun: async (runId: string): Promise<BenchmarkRunDetail> =>
    (await api.get(`/benchmarks/runs/${runId}`)).data,
  adrs: async (): Promise<ADR[]> => (await api.get('/adrs')).data,
  reviews: async (): Promise<Review[]> => (await api.get('/reviews')).data,
}

export const benchmarkMutations = {
  preflight: async (plan: BenchmarkPlan): Promise<BenchmarkPreflight> =>
    (await api.post('/benchmarks/preflight', plan)).data,
  start: async (plan: BenchmarkPlan & { name: string }): Promise<BenchmarkRun> =>
    (
      await api.post('/benchmarks/runs', {
        ...plan,
        confirmation: 'RUN_PAID_DEEPSEEK_BENCHMARK',
      })
    ).data,
  resume: async (runId: string): Promise<BenchmarkRun> =>
    (
      await api.post(`/benchmarks/runs/${runId}/resume`, null, {
        params: { confirmation: 'RUN_PAID_DEEPSEEK_BENCHMARK' },
      })
    ).data,
}

