import { useEffect } from 'react'
import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { z } from 'zod'
import { Bot, FileCheck2, Link2, Save } from 'lucide-react'
import { toast } from 'sonner'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { PageShell } from './components/page-shell'
import { api, queries } from './api'

const schema = z.object({
  title: z.string().min(5), status: z.enum(['draft', 'proposed', 'accepted', 'superseded', 'rejected']), context: z.string().min(10), problem: z.string().min(10), alternatives: z.string().min(3), decision: z.string().min(10), tradeoffs: z.string().min(10), consequences: z.string().min(10), validation_approach: z.string().min(10),
})
type FormData = z.infer<typeof schema>

export function DecisionStudio() {
  const queryClient = useQueryClient()
  const adrs = useQuery({ queryKey: ['adrs'], queryFn: queries.adrs })
  const adr = adrs.data?.[0]
  const form = useForm<FormData>({ resolver: zodResolver(schema), defaultValues: { title: '', status: 'draft', context: '', problem: '', alternatives: '', decision: '', tradeoffs: '', consequences: '', validation_approach: '' } })
  useEffect(() => { if (adr) form.reset({ ...adr, alternatives: adr.alternatives.join('\n') }) }, [adr, form])
  const save = useMutation({ mutationFn: async (values: FormData) => (await api.put(`/adrs/${adr!.id}`, { ...values, alternatives: values.alternatives.split('\n').filter(Boolean), evidence: adr!.evidence })).data, onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['adrs'] }); toast.success('ADR saved with its evidence links') } })
  return (
    <PageShell title='Architecture Decision Studio' description='Author, review, and approve decision records while preserving code and finding evidence.' actions={<Button onClick={form.handleSubmit((values) => save.mutate(values))} disabled={!adr || save.isPending}><Save className='me-2 size-4' />{save.isPending ? 'Saving…' : 'Save ADR'}</Button>}>
      <div className='grid gap-5 xl:grid-cols-[280px_1fr]'>
        <Card className='h-fit shadow-sm'><CardHeader><CardTitle>Decision records</CardTitle><CardDescription>{adrs.data?.length ?? 0} tracked document</CardDescription></CardHeader><CardContent>{adr && <button className='w-full rounded-xl border border-blue-300 bg-blue-50/60 p-4 text-start'><div className='flex items-center justify-between'><Badge variant='outline'>{adr.number}</Badge><Badge className='capitalize'>{adr.status}</Badge></div><p className='mt-3 text-sm font-semibold leading-5'>{adr.title}</p><p className='mt-2 text-xs text-muted-foreground'>Updated {new Date(adr.updated_at).toLocaleDateString()}</p></button>}</CardContent></Card>
        <form onSubmit={form.handleSubmit((values) => save.mutate(values))} className='space-y-5'>
          <Card className='shadow-sm'><CardHeader><div className='flex items-start justify-between'><div><CardTitle>{adr?.number ?? 'Loading…'}</CardTitle><CardDescription>Human-authored architecture record</CardDescription></div>{adr?.ai_generated ? <Badge variant='outline'><Bot className='me-1 size-3' />AI draft</Badge> : <Badge variant='outline' className='border-emerald-200 bg-emerald-50 text-emerald-700'><FileCheck2 className='me-1 size-3' />Human authored</Badge>}</div></CardHeader><CardContent className='grid gap-5'>
            <Field label='Title' error={form.formState.errors.title?.message}><Input {...form.register('title')} /></Field>
            <Field label='Status'><select {...form.register('status')} className='h-10 w-full rounded-md border bg-background px-3 text-sm'><option value='draft'>Draft</option><option value='proposed'>Proposed</option><option value='accepted'>Accepted</option><option value='superseded'>Superseded</option><option value='rejected'>Rejected</option></select></Field>
            <div className='grid gap-5 lg:grid-cols-2'><Field label='Context' error={form.formState.errors.context?.message}><Textarea rows={5} {...form.register('context')} /></Field><Field label='Problem' error={form.formState.errors.problem?.message}><Textarea rows={5} {...form.register('problem')} /></Field></div>
            <Field label='Considered alternatives' hint='One alternative per line' error={form.formState.errors.alternatives?.message}><Textarea rows={4} {...form.register('alternatives')} /></Field>
            <Field label='Decision' error={form.formState.errors.decision?.message}><Textarea rows={5} {...form.register('decision')} /></Field>
            <div className='grid gap-5 lg:grid-cols-2'><Field label='Trade-offs' error={form.formState.errors.tradeoffs?.message}><Textarea rows={5} {...form.register('tradeoffs')} /></Field><Field label='Consequences' error={form.formState.errors.consequences?.message}><Textarea rows={5} {...form.register('consequences')} /></Field></div>
            <Field label='Validation approach' error={form.formState.errors.validation_approach?.message}><Textarea rows={4} {...form.register('validation_approach')} /></Field>
          </CardContent></Card>
          <Card className='shadow-sm'><CardHeader><CardTitle className='flex items-center gap-2'><Link2 className='size-4 text-blue-600' />Associated evidence</CardTitle></CardHeader><CardContent>{adr?.evidence.map((item, index) => <div key={index} className='flex items-center justify-between rounded-lg border bg-slate-50 p-3 text-sm'><span className='font-mono text-xs'>{String(item.path)}{item.line ? `:${item.line}` : ''}</span><Badge variant='outline'>{String(item.finding_id ?? 'source')}</Badge></div>)}</CardContent></Card>
        </form>
      </div>
    </PageShell>
  )
}

function Field({ label, hint, error, children }: { label: string; hint?: string; error?: string; children: React.ReactNode }) {
  return <label className='block'><span className='mb-2 flex justify-between text-sm font-medium'>{label}{hint && <span className='font-normal text-muted-foreground'>{hint}</span>}</span>{children}{error && <span className='mt-1 block text-xs text-red-600'>{error}</span>}</label>
}

