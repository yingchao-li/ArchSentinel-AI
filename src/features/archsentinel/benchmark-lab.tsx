import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { AlertTriangle, Bot, CheckCircle2, Clock3, Coins, Download, FlaskConical, Play, Scale, ShieldCheck, XCircle } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { api, benchmarkMutations, queries } from './api'
import { PageShell } from './components/page-shell'
import { FixtureBadge } from './components/status'
import type { BenchmarkEvaluation, BenchmarkPlan } from './types'

const percent = (value: number | null | undefined) => (value == null ? 'N/A' : `${Math.round(value * 100)}%`)
const money = (value: number | null | undefined, digits = 4) => `$${(value ?? 0).toFixed(digits)}`
const profileName = (evaluation: BenchmarkEvaluation) =>
  `${evaluation.model_id.replace('deepseek-', '')} · ${evaluation.strategy === 'evidence_grounded' ? 'grounded' : 'direct'}`

export function BenchmarkLab() {
  const queryClient = useQueryClient()
  const runs = useQuery({ queryKey: ['benchmark-runs'], queryFn: queries.benchmarks, refetchInterval: 4_000 })
  const config = useQuery({ queryKey: ['benchmark-config'], queryFn: queries.benchmarkConfig })
  const [selectedModels, setSelectedModels] = useState<string[]>(['deepseek-flash', 'deepseek-v4-pro'])
  const [scope, setScope] = useState<'smoke' | 'full'>('smoke')
  const [budget, setBudget] = useState('2.00')
  const [outputTokens, setOutputTokens] = useState('1200')
  const [activeRunId, setActiveRunId] = useState<string | null>(null)

  const plan = useMemo<BenchmarkPlan | null>(() => {
    if (!config.data) return null
    const caseIds = scope === 'smoke' ? config.data.defaults.smoke_case_ids : config.data.dataset.cases.map((item) => item.id)
    return {
      model_ids: selectedModels,
      strategies: ['direct', 'evidence_grounded'],
      case_ids: caseIds,
      budget_usd: Number(budget),
      max_requests: config.data.defaults.max_requests,
      output_token_limit: Number(outputTokens),
    }
  }, [budget, config.data, outputTokens, scope, selectedModels])

  const preflight = useMutation({ mutationFn: benchmarkMutations.preflight })
  const start = useMutation({
    mutationFn: benchmarkMutations.start,
    onSuccess: (run) => {
      setActiveRunId(run.id)
      void queryClient.invalidateQueries({ queryKey: ['benchmark-runs'] })
    },
  })
  const resume = useMutation({
    mutationFn: benchmarkMutations.resume,
    onSuccess: (run) => {
      setActiveRunId(run.id)
      void queryClient.invalidateQueries({ queryKey: ['benchmark-runs'] })
    },
  })
  const latestRealRun = runs.data?.find((item) => !item.is_fixture)
  const detailRunId = activeRunId ?? latestRealRun?.id ?? null
  const detail = useQuery({
    queryKey: ['benchmark-run', detailRunId],
    queryFn: () => queries.benchmarkRun(detailRunId!),
    enabled: Boolean(detailRunId),
    refetchInterval: (query) => {
      const status = query.state.data?.run.status
      return status === 'running' || status === 'pending' ? 2_000 : false
    },
  })
  const fixtureRun = runs.data?.find((item) => item.is_fixture)
  const displayRun = detail.data?.run ?? latestRealRun ?? fixtureRun
  const evaluations = detail.data?.evaluations ?? []
  const completedEvaluations = evaluations.filter((item) => item.status === 'completed')
  const failedEvaluations = evaluations.filter((item) => item.status === 'failed')

  const performanceData = useMemo(() => {
    const groups = new Map<string, BenchmarkEvaluation[]>()
    completedEvaluations.forEach((item) => {
      const key = profileName(item)
      groups.set(key, [...(groups.get(key) ?? []), item])
    })
    return [...groups.entries()].map(([profile, items]) => ({
      profile,
      F1: Math.round((items.reduce((sum, item) => sum + Number(item.metrics_json.f1 ?? 0), 0) / items.length) * 100),
      Citations: Math.round((items.reduce((sum, item) => sum + Number(item.metrics_json.citation_validity ?? 0), 0) / items.length) * 100),
    }))
  }, [completedEvaluations])

  const costLatencyData = useMemo(
    () => completedEvaluations.map((item) => ({
      profile: `${item.case_id} · ${profileName(item)}`,
      latency: item.latency_ms ?? 0,
      cost: Number(((item.cost_usd ?? 0) * 1000).toFixed(3)),
    })),
    [completedEvaluations]
  )

  const responseCase = completedEvaluations[0]?.case_id
  const responseComparisons = completedEvaluations.filter((item) => item.case_id === responseCase)
  const requestCount = plan ? plan.case_ids.length * plan.model_ids.length * plan.strategies.length : 0
  const canPreflight = Boolean(plan && plan.model_ids.length && Number.isFinite(plan.budget_usd) && plan.budget_usd > 0)
  const canRun = Boolean(config.data?.configured && preflight.data?.within_budget && preflight.data.within_request_limit && plan && !start.isPending)
  const progress = detail.data?.progress
  const progressPercent = progress?.total ? Math.round(((progress.completed + progress.failed) / progress.total) * 100) : 0
  const exportBase = displayRun && !displayRun.is_fixture && displayRun.status.startsWith('completed')
    ? `${api.defaults.baseURL}/benchmarks/runs/${displayRun.id}/export`
    : null

  const toggleModel = (modelId: string, checked: boolean) => {
    setSelectedModels((current) => (checked ? [...new Set([...current, modelId])] : current.filter((id) => id !== modelId)))
    preflight.reset()
  }

  return (
    <PageShell
      title='AI Benchmark Lab'
      description='Compare DeepSeek models with direct and evidence-grounded analysis. Every chart is backed by persisted execution records.'
      actions={<Badge variant={config.data?.configured ? 'default' : 'outline'} className={config.data?.configured ? 'bg-emerald-600' : ''}>{config.data?.configured ? 'DeepSeek configured' : 'Fixture mode · no API key'}</Badge>}
    >
      <Card className='shadow-sm'>
        <CardHeader>
          <div className='flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between'>
            <div><CardTitle>Experiment configuration</CardTitle><CardDescription>Two strategies share the same scenarios and hidden scoring rubrics. Paid execution requires preflight and explicit confirmation.</CardDescription></div>
            <Badge variant='outline'>Hard budget {money(Number(budget), 2)}</Badge>
          </div>
        </CardHeader>
        <CardContent className='space-y-5'>
          <div className='grid gap-5 lg:grid-cols-[1.2fr_.8fr_.8fr_.8fr]'>
            <div>
              <Label className='mb-2 block'>Models</Label>
              <div className='grid gap-2'>
                {config.data?.models.map((model) => (
                  <label key={model.id} className='flex items-center gap-3 rounded-lg border px-3 py-2.5'>
                    <Checkbox checked={selectedModels.includes(model.id)} onCheckedChange={(value) => toggleModel(model.id, value === true)} />
                    <span><span className='block text-sm font-medium'>{model.display_name}</span><span className='font-mono text-xs text-muted-foreground'>{model.id}</span></span>
                  </label>
                ))}
              </div>
            </div>
            <div>
              <Label className='mb-2 block'>Run scope</Label>
              <Select value={scope} onValueChange={(value: 'smoke' | 'full') => { setScope(value); preflight.reset() }}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent><SelectItem value='smoke'>2-case smoke test</SelectItem><SelectItem value='full'>15-case full matrix</SelectItem></SelectContent>
              </Select>
              <p className='mt-2 text-xs text-muted-foreground'>{requestCount} requests · direct + grounded</p>
            </div>
            <div>
              <Label htmlFor='benchmark-budget' className='mb-2 block'>Maximum budget (USD)</Label>
              <Input id='benchmark-budget' inputMode='decimal' value={budget} onChange={(event) => { setBudget(event.target.value); preflight.reset() }} />
              <p className='mt-2 text-xs text-muted-foreground'>Execution stops before exceeding this limit.</p>
            </div>
            <div>
              <Label htmlFor='benchmark-output-tokens' className='mb-2 block'>Output token limit</Label>
              <Input id='benchmark-output-tokens' inputMode='numeric' value={outputTokens} onChange={(event) => { setOutputTokens(event.target.value); preflight.reset() }} />
              <p className='mt-2 text-xs text-muted-foreground'>Applied to every provider request.</p>
            </div>
          </div>
          <div className='flex flex-col gap-3 rounded-xl border bg-muted/35 p-4 lg:flex-row lg:items-center lg:justify-between'>
            <div className='flex items-start gap-3'><ShieldCheck className='mt-0.5 size-5 text-blue-600' /><div><p className='font-medium'>Conservative preflight</p><p className='text-sm text-muted-foreground'>Uses peak pricing, no cache discount, and the maximum output allowance. No API request is made.</p></div></div>
            <div className='flex flex-wrap gap-2'>
              <Button variant='outline' disabled={!canPreflight || preflight.isPending} onClick={() => plan && preflight.mutate(plan)}>{preflight.isPending ? 'Estimating…' : 'Calculate preflight'}</Button>
              <AlertDialog>
                <AlertDialogTrigger asChild><Button disabled={!canRun}><Play className='me-2 size-4' />Run paid experiment</Button></AlertDialogTrigger>
                <AlertDialogContent>
                  <AlertDialogHeader><AlertDialogTitle>Start paid DeepSeek requests?</AlertDialogTitle><AlertDialogDescription>This explicitly authorizes {preflight.data?.request_count ?? requestCount} API requests with a hard budget of {money(plan?.budget_usd, 2)}. The conservative maximum estimate is {money(preflight.data?.maximum_estimated_cost_usd)}. Results and provider usage will be persisted.</AlertDialogDescription></AlertDialogHeader>
                  <AlertDialogFooter><AlertDialogCancel>Cancel</AlertDialogCancel><AlertDialogAction onClick={() => plan && start.mutate({ ...plan, name: `${scope === 'smoke' ? 'Smoke' : 'Full'} DeepSeek evidence comparison` })}>Confirm and start</AlertDialogAction></AlertDialogFooter>
                </AlertDialogContent>
              </AlertDialog>
            </div>
          </div>
          {preflight.data && <div className={`flex items-center gap-3 rounded-lg border px-4 py-3 text-sm ${preflight.data.within_budget && preflight.data.within_request_limit ? 'border-emerald-200 bg-emerald-50 text-emerald-900' : 'border-red-200 bg-red-50 text-red-900'}`}>{preflight.data.within_budget ? <CheckCircle2 className='size-4' /> : <AlertTriangle className='size-4' />}<span>{preflight.data.request_count} requests · maximum estimate {money(preflight.data.maximum_estimated_cost_usd)} · pricing effective {preflight.data.pricing_effective_date}</span></div>}
          {!config.data?.configured && <p className='text-sm text-amber-700'>The backend has no <code>DEEPSEEK_API_KEY</code>. Fixture results remain available, but real execution is disabled.</p>}
        </CardContent>
      </Card>

      {progress && <Card className='shadow-sm'><CardContent className='space-y-3 p-5'><div className='flex items-center justify-between'><div><p className='font-medium'>Experiment progress</p><p className='text-sm text-muted-foreground'>{detail.data?.run.status.replace(/_/g, ' ')} · {progress.completed} completed · {progress.failed} failed · {progress.pending} pending</p></div><strong>{progressPercent}%</strong></div><div className='h-2 overflow-hidden rounded-full bg-muted'><div className='h-full bg-blue-600 transition-all' style={{ width: `${progressPercent}%` }} /></div>{detail.data?.run.status === 'budget_stopped' && <Button variant='outline' size='sm' onClick={() => resume.mutate(detail.data!.run.id)}>Resume remaining requests</Button>}</CardContent></Card>}

      {displayRun && <>
        {exportBase && <div className='flex flex-wrap justify-end gap-2'><Button asChild variant='outline'><a href={`${exportBase}/results.json`} download><Download className='me-2 size-4' />Export results JSON</a></Button><Button asChild variant='outline'><a href={`${exportBase}/summary.json`} download><Download className='me-2 size-4' />Export summary JSON</a></Button><Button asChild><a href={`${exportBase}/report.html`} download><Download className='me-2 size-4' />Export HTML report</a></Button></div>}
        <div className='grid gap-3 sm:grid-cols-2 lg:grid-cols-4'>
          <Card><CardContent className='flex gap-3 p-4'><Scale className='size-5 text-blue-600' /><div><p className='text-xl font-semibold'>{percent(displayRun.f1)}</p><p className='text-xs text-muted-foreground'>F1 ({displayRun.completed_cases}/{displayRun.total_cases})</p></div></CardContent></Card>
          <Card><CardContent className='flex gap-3 p-4'><Clock3 className='size-5 text-indigo-600' /><div><p className='text-xl font-semibold'>{displayRun.latency_ms ?? 0} ms</p><p className='text-xs text-muted-foreground'>Recorded provider latency</p></div></CardContent></Card>
          <Card><CardContent className='flex gap-3 p-4'><Coins className='size-5 text-emerald-600' /><div><p className='text-xl font-semibold'>{money(displayRun.spent_cost_usd)}</p><p className='text-xs text-muted-foreground'>{displayRun.tokens ?? 0} provider tokens</p></div></CardContent></Card>
          <Card><CardContent className='flex gap-3 p-4'><FlaskConical className='size-5 text-amber-600' /><div><p className='text-xl font-semibold'>{displayRun.completed_cases}</p><p className='text-xs text-muted-foreground'>{displayRun.is_fixture ? 'Completed fixture cases' : 'Persisted evaluations'}</p></div></CardContent></Card>
        </div>

        <Tabs defaultValue='performance' className='space-y-4'>
          <TabsList className='max-w-full overflow-x-auto'><TabsTrigger value='performance'>Performance</TabsTrigger><TabsTrigger value='responses'>Responses</TabsTrigger><TabsTrigger value='failures'>Failed cases</TabsTrigger><TabsTrigger value='history'>Run history</TabsTrigger></TabsList>
          <TabsContent value='performance' className='grid gap-5 xl:grid-cols-2'>
            <Card className='shadow-sm'><CardHeader><div className='flex items-start justify-between'><div><CardTitle>Accuracy and evidence</CardTitle><CardDescription>Persisted model/strategy aggregates</CardDescription></div>{displayRun.is_fixture && <FixtureBadge />}</div></CardHeader><CardContent><div className='h-[320px]'><ResponsiveContainer width='100%' height='100%'><BarChart data={performanceData.length ? performanceData : [{ profile: 'fixture', F1: Math.round((displayRun.f1 ?? 0) * 100), Citations: Math.round((displayRun.citation_validity ?? 0) * 100) }]} margin={{ bottom: 55 }}><CartesianGrid strokeDasharray='3 3' vertical={false} /><XAxis dataKey='profile' angle={-20} textAnchor='end' interval={0} tick={{ fontSize: 10 }} /><YAxis domain={[0, 100]} unit='%' /><Tooltip /><Legend /><Bar dataKey='F1' fill='#2563eb' radius={[5, 5, 0, 0]} /><Bar dataKey='Citations' fill='#10b981' radius={[5, 5, 0, 0]} /></BarChart></ResponsiveContainer></div></CardContent></Card>
            <Card className='shadow-sm'><CardHeader><CardTitle>Cost and latency</CardTitle><CardDescription>Cost is shown in milli-dollars; latency in milliseconds</CardDescription></CardHeader><CardContent><div className='h-[320px]'>{costLatencyData.length ? <ResponsiveContainer width='100%' height='100%'><BarChart data={costLatencyData.slice(0, 20)} margin={{ bottom: 60 }}><CartesianGrid strokeDasharray='3 3' vertical={false} /><XAxis dataKey='profile' angle={-25} textAnchor='end' interval={0} tick={{ fontSize: 9 }} /><YAxis /><Tooltip /><Legend /><Bar dataKey='latency' name='Latency ms' fill='#6366f1' radius={[4, 4, 0, 0]} /><Bar dataKey='cost' name='Cost × $0.001' fill='#059669' radius={[4, 4, 0, 0]} /></BarChart></ResponsiveContainer> : <div className='grid h-full place-items-center text-sm text-muted-foreground'>Real provider usage appears after an authorized run.</div>}</div></CardContent></Card>
          </TabsContent>
          <TabsContent value='responses'><Card className='shadow-sm'><CardHeader><CardTitle>Side-by-side final answers</CardTitle><CardDescription>{responseCase ? `Case ${responseCase}` : 'Available after a real evaluation completes'} · private reasoning is never stored or displayed</CardDescription></CardHeader><CardContent><div className='grid gap-4 xl:grid-cols-2'>{responseComparisons.map((item) => { const output = item.response_json?.final; return <article key={item.id} className='rounded-xl border p-4'><div className='mb-4 flex items-center justify-between gap-2'><div><p className='font-medium'>{profileName(item)}</p><p className='text-xs text-muted-foreground'>{item.case_id} · {item.latency_ms} ms · {money(item.cost_usd)}</p></div><Badge className='bg-emerald-600'>verified record</Badge></div><div className='space-y-3'>{output?.findings?.map((finding) => <div key={`${item.id}-${finding.finding_type}`} className='rounded-lg bg-muted/50 p-3'><div className='flex items-center gap-2'><Badge variant='outline'>{finding.finding_type}</Badge><span className='font-medium'>{finding.title}</span></div><p className='mt-2 text-sm text-muted-foreground'>{finding.summary}</p><div className='mt-2 flex flex-wrap gap-1'>{finding.citations.map((citation) => <code key={`${citation.path}-${citation.line_start}`} className='rounded bg-background px-2 py-1 text-[11px]'>{citation.path}{citation.line_start ? `:${citation.line_start}-${citation.line_end}` : ''}</code>)}</div></div>) ?? <p className='text-sm text-muted-foreground'>No findings returned.</p>}</div></article> })}{!responseComparisons.length && <div className='col-span-full rounded-xl border border-dashed p-10 text-center text-sm text-muted-foreground'>Run the two-case smoke test to compare direct and grounded final answers.</div>}</div></CardContent></Card></TabsContent>
          <TabsContent value='failures'><Card className='shadow-sm'><CardHeader><CardTitle>Failed-case analysis</CardTitle><CardDescription>Provider, parsing, timeout, and schema failures remain inspectable</CardDescription></CardHeader><CardContent>{failedEvaluations.length ? <Table><TableHeader><TableRow><TableHead>Case</TableHead><TableHead>Model</TableHead><TableHead>Strategy</TableHead><TableHead>Error</TableHead></TableRow></TableHeader><TableBody>{failedEvaluations.map((item) => <TableRow key={item.id}><TableCell>{item.case_id}</TableCell><TableCell>{item.model_id}</TableCell><TableCell>{item.strategy.replace('_', ' ')}</TableCell><TableCell><span className='flex items-center gap-2 text-red-700'><XCircle className='size-4' />{String(item.error_json?.code ?? 'failed')}</span></TableCell></TableRow>)}</TableBody></Table> : <div className='flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900'><CheckCircle2 className='size-4' />No persisted failures in the selected real run.</div>}</CardContent></Card></TabsContent>
          <TabsContent value='history'><Card className='shadow-sm'><CardHeader><CardTitle>Historical experiment runs</CardTitle><CardDescription>Configuration, source, budget, and fixture status remain explicit</CardDescription></CardHeader><CardContent><Table><TableHeader><TableRow><TableHead>Run</TableHead><TableHead>Evaluator</TableHead><TableHead>Strategy</TableHead><TableHead>Cost</TableHead><TableHead>Result</TableHead></TableRow></TableHeader><TableBody>{runs.data?.map((item) => <TableRow key={item.id} className='cursor-pointer' onClick={() => !item.is_fixture && setActiveRunId(item.id)}><TableCell><div className='flex items-center gap-2'><Bot className='size-4 text-muted-foreground' /><div><p className='font-medium'>{item.name}</p><p className='font-mono text-[10px] text-muted-foreground'>{item.id}</p></div></div></TableCell><TableCell><p className='text-sm'>{item.model_id}</p><p className='text-xs text-muted-foreground'>{item.provider}</p></TableCell><TableCell>{item.strategy.replace(/_/g, ' ')}</TableCell><TableCell>{money(item.spent_cost_usd)}</TableCell><TableCell><div className='flex items-center gap-2'><Badge className={item.status.startsWith('completed') ? 'bg-emerald-600' : ''}>{item.status}</Badge>{item.is_fixture && <FixtureBadge />}</div></TableCell></TableRow>)}</TableBody></Table></CardContent></Card></TabsContent>
        </Tabs>
      </>}
    </PageShell>
  )
}
