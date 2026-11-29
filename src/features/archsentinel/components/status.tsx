import { AlertTriangle, Bot, CheckCircle2, FlaskConical } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'

export function VerificationBadge({ status }: { status: string }) {
  const verified = status === 'verified' || status === 'test_failure'
  return (
    <Badge variant='outline' className={cn('gap-1.5 rounded-full', verified ? 'border-emerald-200 bg-emerald-50 text-emerald-700' : 'border-indigo-200 bg-indigo-50 text-indigo-700')}>
      {verified ? <CheckCircle2 className='size-3' /> : <Bot className='size-3' />}
      {verified ? 'Verified evidence' : 'AI recommendation'}
    </Badge>
  )
}

export function FixtureBadge() {
  return <Badge variant='outline' className='gap-1.5 rounded-full border-amber-200 bg-amber-50 text-amber-700'><FlaskConical className='size-3' />Fixture result</Badge>
}

export function SeverityBadge({ severity }: { severity: string }) {
  const style = severity === 'critical' ? 'border-red-200 bg-red-50 text-red-700' : severity === 'high' ? 'border-amber-200 bg-amber-50 text-amber-700' : 'border-slate-200 bg-slate-50 text-slate-700'
  return <Badge variant='outline' className={cn('gap-1 rounded-full capitalize', style)}><AlertTriangle className='size-3' />{severity}</Badge>
}

