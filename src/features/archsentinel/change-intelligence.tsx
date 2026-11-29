import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { DiffEditor } from '@monaco-editor/react'
import { ArrowRight, Braces, FileCode2, GitCompareArrows, Network } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { PageShell } from './components/page-shell'
import { SeverityBadge, VerificationBadge } from './components/status'
import { queries } from './api'

export function ChangeIntelligence() {
  const [activeFinding, setActiveFinding] = useState<string | null>(null)
  const repositories = useQuery({ queryKey: ['repositories'], queryFn: queries.repositories })
  const repository = repositories.data?.[0]
  const changes = useQuery({ queryKey: ['changes', repository?.id], queryFn: () => queries.changes(repository!.id), enabled: Boolean(repository) })
  const baseline = useQuery({ queryKey: ['source', repository?.id, 'baseline'], queryFn: () => queries.source(repository!.id, 'openapi/baseline.json'), enabled: Boolean(repository) })
  const current = useQuery({ queryKey: ['source', repository?.id, 'current'], queryFn: () => queries.source(repository!.id, 'openapi/current.json'), enabled: Boolean(repository) })
  const findings = changes.data?.findings ?? []
  return (
    <PageShell title='Change Intelligence' description='Compare controlled revisions and inspect evidence-backed impact without mixing deterministic results with model suggestions.' actions={<Button variant='outline'><GitCompareArrows className='me-2 size-4' />{changes.data?.from_commit ?? '…'} <ArrowRight className='mx-2 size-3' /> {changes.data?.to_commit ?? '…'}</Button>}>
      <div className='grid gap-3 sm:grid-cols-3'>
        <Card><CardContent className='flex items-center gap-3 p-4'><FileCode2 className='size-5 text-blue-600' /><div><p className='text-xl font-semibold'>{changes.data?.modified_files?.length ?? 0}</p><p className='text-xs text-muted-foreground'>Modified files</p></div></CardContent></Card>
        <Card><CardContent className='flex items-center gap-3 p-4'><Network className='size-5 text-indigo-600' /><div><p className='text-xl font-semibold'>{changes.data?.added_dependencies?.length ?? 0}</p><p className='text-xs text-muted-foreground'>Added dependencies</p></div></CardContent></Card>
        <Card><CardContent className='flex items-center gap-3 p-4'><Braces className='size-5 text-amber-600' /><div><p className='text-xl font-semibold'>{findings.length}</p><p className='text-xs text-muted-foreground'>Verified findings</p></div></CardContent></Card>
      </div>
      <div className='grid gap-5 xl:grid-cols-[360px_1fr]'>
        <Card className='shadow-sm'><CardHeader><CardTitle>Findings</CardTitle><CardDescription>Rule results with supporting evidence</CardDescription></CardHeader><CardContent className='space-y-3'>
          {findings.map((finding) => <button key={finding.id} onClick={() => setActiveFinding(finding.id)} className={`w-full rounded-xl border p-4 text-start transition ${activeFinding === finding.id ? 'border-blue-300 bg-blue-50/60 ring-2 ring-blue-100' : 'hover:bg-slate-50'}`}><div className='flex flex-wrap gap-2'><SeverityBadge severity={finding.severity} /><VerificationBadge status={finding.verification} /></div><p className='mt-3 text-sm font-semibold'>{finding.title}</p><p className='mt-2 text-xs leading-5 text-muted-foreground'>{finding.summary}</p><p className='mt-3 font-mono text-[11px] text-blue-700'>{finding.rule_id}</p></button>)}
        </CardContent></Card>
        <Card className='overflow-hidden shadow-sm'><Tabs defaultValue='api-diff'><div className='flex items-center justify-between border-b px-4 py-2'><TabsList><TabsTrigger value='api-diff'>OpenAPI diff</TabsTrigger><TabsTrigger value='files'>Changed files</TabsTrigger><TabsTrigger value='ai'>AI suggestions</TabsTrigger></TabsList><Badge variant='outline' className='border-emerald-200 bg-emerald-50 text-emerald-700'>Deterministic</Badge></div>
          <TabsContent value='api-diff' className='m-0'><DiffEditor height='590px' language='json' original={baseline.data?.content ?? ''} modified={current.data?.content ?? ''} theme='vs' options={{ readOnly: true, renderSideBySide: true, minimap: { enabled: false }, fontSize: 12, scrollBeyondLastLine: false }} /></TabsContent>
          <TabsContent value='files' className='m-0 p-5'><div className='overflow-hidden rounded-lg border'>{changes.data?.modified_files?.map((file) => <div key={file.path} className='flex items-center justify-between border-b p-4 last:border-0'><div><p className='font-mono text-sm'>{file.path}</p><p className='mt-1 text-xs text-muted-foreground'>Affected module: {file.module}</p></div><Badge variant='outline'>{file.status}</Badge></div>)}</div></TabsContent>
          <TabsContent value='ai' className='m-0 p-8'><div className='rounded-xl border border-dashed p-10 text-center'><h3 className='font-semibold'>No AI recommendation has been generated</h3><p className='mx-auto mt-2 max-w-lg text-sm leading-6 text-muted-foreground'>{changes.data?.notice}</p><Button className='mt-5' disabled>Configure a provider to run</Button></div></TabsContent>
        </Tabs></Card>
      </div>
    </PageShell>
  )
}

