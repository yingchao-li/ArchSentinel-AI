import { useQuery } from '@tanstack/react-query'
import { Download, FileJson2, FileText, History, ShieldCheck } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { PageShell } from './components/page-shell'
import { api, queries } from './api'

const reports = [
  { title: 'Architecture change report', description: 'Verified findings, analyzed commit, evidence and methodology.', icon: FileText, format: 'Markdown', endpoint: 'architecture.md' },
  { title: 'Machine-readable evidence report', description: 'Repository metadata and complete deterministic finding payloads.', icon: FileJson2, format: 'JSON', endpoint: 'architecture.json' },
]

export function Reports() {
  const repositories = useQuery({ queryKey: ['repositories'], queryFn: queries.repositories })
  const repository = repositories.data?.[0]
  return (
    <PageShell title='Reports & Documentation' description='Export traceable architecture records with evidence links, timestamps, revision identifiers, and methodology.'>
      <div className='grid gap-5 lg:grid-cols-2'>{reports.map(({ title, description, icon: Icon, format, endpoint }) => <Card key={endpoint} className='shadow-sm'><CardHeader><div className='flex size-11 items-center justify-center rounded-xl bg-blue-50 text-blue-700'><Icon className='size-5' /></div><CardTitle className='mt-4'>{title}</CardTitle><CardDescription>{description}</CardDescription></CardHeader><CardContent><div className='mb-4 grid gap-2 rounded-lg border bg-slate-50 p-3 text-xs'><div className='flex justify-between'><span className='text-muted-foreground'>Repository</span><span>{repository?.name ?? 'Loading…'}</span></div><div className='flex justify-between'><span className='text-muted-foreground'>Commit</span><span className='font-mono'>{repository?.analyzed_commit ?? '…'}</span></div><div className='flex justify-between'><span className='text-muted-foreground'>Format</span><span>{format}</span></div></div><Button variant='outline' className='w-full' asChild><a href={`${api.defaults.baseURL}/reports/${endpoint}`} download><Download className='me-2 size-4' />Export {format}</a></Button></CardContent></Card>)}</div>
      <Card className='shadow-sm'><CardHeader><CardTitle className='flex items-center gap-2'><History className='size-4 text-indigo-600' />Documentation status</CardTitle></CardHeader><CardContent className='grid gap-3 sm:grid-cols-2 lg:grid-cols-4'>{['Architecture overview', 'Evaluation methodology', 'Threat model', 'Deployment guide'].map((name) => <div key={name} className='flex items-center gap-3 rounded-lg border p-3'><ShieldCheck className='size-4 text-emerald-600' /><div><p className='text-sm font-medium'>{name}</p><p className='text-xs text-muted-foreground'>Version controlled</p></div></div>)}</CardContent></Card>
    </PageShell>
  )
}

