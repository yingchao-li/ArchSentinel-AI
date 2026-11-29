import { Link } from '@tanstack/react-router'
import { useQuery } from '@tanstack/react-query'
import { ArrowRight, Blocks, Bot, CircleDot, FileCheck2, GitCommitHorizontal, GitPullRequestArrow, Network, ShieldAlert } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { PageShell } from '@/features/archsentinel/components/page-shell'
import { SeverityBadge, VerificationBadge } from '@/features/archsentinel/components/status'
import { queries } from '@/features/archsentinel/api'

const kpiConfig = [
  ['repositories', 'Connected repositories', Network],
  ['analyzed_commits', 'Analyzed commits', GitCommitHorizontal],
  ['components', 'Architecture components', Blocks],
  ['violations', 'Verified findings', ShieldAlert],
  ['reviews', 'PR reviews', GitPullRequestArrow],
  ['benchmark_runs', 'Evaluation runs', Bot],
] as const

export function Dashboard() {
  const { data, isLoading, isError } = useQuery({ queryKey: ['overview'], queryFn: queries.overview })
  return (
    <PageShell
      eyebrow='Evidence-backed engineering'
      title='Architecture intelligence, grounded in code'
      description='Inspect structural changes, deterministic governance findings, AI evaluations, and architecture decisions from one traceable workspace.'
      actions={<><Button variant='outline' asChild><Link to='/reports'>Export report</Link></Button><Button asChild><Link to='/demos'>Open Demo Center <ArrowRight className='ms-1 size-4' /></Link></Button></>}
    >
      {isError && <div className='rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700'>The API is unavailable. Start it with <code>npm run dev:api</code>.</div>}
      <div className='grid gap-3 sm:grid-cols-2 xl:grid-cols-3'>
        {kpiConfig.map(([key, label, Icon]) => (
          <Card key={key} className='border-slate-200 shadow-sm'>
            <CardContent className='flex items-center gap-4 p-5'>
              <div className='flex size-11 items-center justify-center rounded-xl bg-blue-50 text-blue-700'><Icon className='size-5' /></div>
              <div><p className='text-sm text-muted-foreground'>{label}</p>{isLoading ? <Skeleton className='mt-2 h-7 w-14' /> : <p className='mt-0.5 text-2xl font-semibold tracking-tight'>{data?.kpis?.[key] ?? 0}</p>}</div>
            </CardContent>
          </Card>
        ))}
      </div>
      <div className='grid gap-5 xl:grid-cols-[1.35fr_0.65fr]'>
        <Card className='shadow-sm'>
          <CardHeader className='border-b'><div className='flex items-center justify-between'><div><CardTitle>Recent evidence activity</CardTitle><CardDescription>Persisted findings from the current analyzed revision</CardDescription></div><Button variant='ghost' size='sm' asChild><Link to='/changes'>View changes <ArrowRight className='ms-1 size-4' /></Link></Button></div></CardHeader>
          <CardContent className='p-0'>
            {(data?.recent_activity ?? []).map((activity: Record<string, string>) => (
              <div key={activity.id} className='flex flex-col gap-3 border-b p-5 last:border-b-0 sm:flex-row sm:items-center'>
                <div className='flex size-9 shrink-0 items-center justify-center rounded-lg bg-slate-100'><CircleDot className='size-4 text-slate-600' /></div>
                <div className='min-w-0 flex-1'><p className='truncate text-sm font-medium'>{activity.title}</p><p className='mt-1 text-xs text-muted-foreground'>{new Date(activity.timestamp).toLocaleString()}</p></div>
                <div className='flex gap-2'><SeverityBadge severity={activity.severity} /><VerificationBadge status='verified' /></div>
              </div>
            ))}
          </CardContent>
        </Card>
        <div className='space-y-5'>
          <Card className='border-blue-200 bg-gradient-to-br from-blue-50 to-white shadow-sm'>
            <CardHeader><CardTitle className='flex items-center gap-2'><Network className='size-5 text-blue-700' />Architecture explorer</CardTitle><CardDescription>Navigate modules and every extracted dependency with source-level evidence.</CardDescription></CardHeader>
            <CardContent><Button className='w-full' asChild><Link to='/architecture'>Explore evidence graph</Link></Button></CardContent>
          </Card>
          <Card className='shadow-sm'>
            <CardHeader><CardTitle className='flex items-center gap-2'><FileCheck2 className='size-5 text-indigo-600' />Record integrity</CardTitle></CardHeader>
            <CardContent className='space-y-3 text-sm'><div className='flex justify-between'><span className='text-muted-foreground'>ADRs tracked</span><span className='font-semibold'>{data?.kpis?.adrs ?? 0}</span></div><div className='flex justify-between'><span className='text-muted-foreground'>AI findings published</span><span className='font-semibold'>0</span></div><p className='border-t pt-3 text-xs leading-5 text-muted-foreground'>{data?.methodology}</p></CardContent>
          </Card>
        </div>
      </div>
    </PageShell>
  )
}
