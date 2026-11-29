import { useQuery } from '@tanstack/react-query'
import { CheckCircle2, FileDiff, GitPullRequestArrow, MessageSquareText, TestTube2, XCircle } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { PageShell } from './components/page-shell'
import { queries } from './api'

export function ReviewCenter() {
  const reviews = useQuery({ queryKey: ['reviews'], queryFn: queries.reviews })
  const review = reviews.data?.[0]
  return (
    <PageShell title='Pull Request Review Center' description='Review architecture impact and prepare comments locally. Publication requires a separate explicit authenticated action.' actions={<Button disabled><MessageSquareText className='me-2 size-4' />Publish comment</Button>}>
      {review && <>
        <Card className='shadow-sm'><CardContent className='flex flex-col gap-4 p-5 lg:flex-row lg:items-center'><div className='flex size-12 items-center justify-center rounded-xl bg-indigo-50 text-indigo-700'><GitPullRequestArrow className='size-6' /></div><div className='flex-1'><div className='flex flex-wrap items-center gap-2'><span className='font-mono text-sm text-muted-foreground'>#{review.number}</span><h2 className='font-semibold'>{review.title}</h2><Badge variant='outline' className='border-amber-200 bg-amber-50 text-amber-700'>Changes requested</Badge><Badge variant='outline'>Local fixture</Badge></div><p className='mt-2 text-sm text-muted-foreground'>by {review.author} · {review.changed_files.length} changed files · no external side effects</p></div><Badge variant='outline' className='border-slate-300'>{review.publication_status.replace('_', ' ')}</Badge></CardContent></Card>
        <div className='grid gap-5 xl:grid-cols-[1.2fr_0.8fr]'>
          <Card className='shadow-sm'><CardHeader><CardTitle className='flex items-center gap-2'><FileDiff className='size-4 text-blue-600' />Changed files</CardTitle><CardDescription>Architecture modules inferred from the repository graph</CardDescription></CardHeader><CardContent><Table><TableHeader><TableRow><TableHead>Path</TableHead><TableHead className='text-right'>Additions</TableHead><TableHead className='text-right'>Deletions</TableHead></TableRow></TableHeader><TableBody>{review.changed_files.map((file) => <TableRow key={file.path}><TableCell className='font-mono text-xs'>{file.path}</TableCell><TableCell className='text-right text-emerald-700'>+{file.additions}</TableCell><TableCell className='text-right text-red-700'>−{file.deletions}</TableCell></TableRow>)}</TableBody></Table></CardContent></Card>
          <Card className='shadow-sm'><CardHeader><CardTitle className='flex items-center gap-2'><TestTube2 className='size-4 text-indigo-600' />Test evidence</CardTitle></CardHeader><CardContent className='space-y-3'>{review.test_results.map((test) => <div key={test.name} className='rounded-lg border border-red-200 bg-red-50 p-4'><div className='flex items-start gap-3'>{test.status === 'passed' ? <CheckCircle2 className='size-5 text-emerald-600' /> : <XCircle className='size-5 text-red-600' />}<div><p className='break-all font-mono text-xs font-semibold'>{test.name}</p><p className='mt-1 text-xs text-red-700'>{test.status} · {test.duration_ms} ms</p></div></div></div>)}</CardContent></Card>
        </div>
        <Card className='shadow-sm'><CardHeader><CardTitle>Prepared review summary</CardTitle><CardDescription>Generated locally from persisted deterministic findings</CardDescription></CardHeader><CardContent><div className='rounded-xl border bg-slate-50 p-5 text-sm leading-7'>{review.summary}</div><div className='mt-4 flex flex-wrap gap-2'>{review.finding_ids.map((id: string) => <Badge key={id} variant='outline' className='font-mono'>{id}</Badge>)}</div></CardContent></Card>
      </>}
    </PageShell>
  )
}

