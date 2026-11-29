import type { ReactNode } from 'react'
import { Bell, Search, ShieldCheck } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Header } from '@/components/layout/header'
import { Main } from '@/components/layout/main'
import { SidebarTrigger } from '@/components/ui/sidebar'

type PageShellProps = {
  eyebrow?: string
  title: string
  description: string
  actions?: ReactNode
  children: ReactNode
}

export function PageShell({ eyebrow = 'Architecture workspace', title, description, actions, children }: PageShellProps) {
  return (
    <>
      <Header fixed>
        <SidebarTrigger className='-ms-1 md:hidden' />
        <div className='relative hidden max-w-sm flex-1 md:block'>
          <Search className='pointer-events-none absolute start-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground' />
          <input aria-label='Global search' placeholder='Search evidence, modules, ADRs…' className='h-9 w-full rounded-lg border bg-muted/40 ps-9 pe-3 text-sm outline-none transition focus:border-primary focus:bg-background focus:ring-2 focus:ring-primary/10' />
        </div>
        <div className='ms-auto flex items-center gap-2'>
          <Badge variant='outline' className='hidden gap-1.5 rounded-full border-emerald-200 bg-emerald-50 text-emerald-700 sm:flex'>
            <span className='size-1.5 rounded-full bg-emerald-500' /> API connected
          </Badge>
          <Button variant='ghost' size='icon' aria-label='Notifications'><Bell className='size-4' /></Button>
        </div>
      </Header>
      <Main className='space-y-6'>
        <div className='flex flex-col justify-between gap-4 lg:flex-row lg:items-end'>
          <div>
            <div className='mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-primary'><ShieldCheck className='size-3.5' />{eyebrow}</div>
            <h1 className='text-3xl font-semibold tracking-tight text-slate-950'>{title}</h1>
            <p className='mt-2 max-w-3xl text-sm leading-6 text-muted-foreground'>{description}</p>
          </div>
          {actions && <div className='flex shrink-0 flex-wrap gap-2'>{actions}</div>}
        </div>
        {children}
      </Main>
    </>
  )
}

