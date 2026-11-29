import { useLayout } from '@/context/layout-provider'
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarRail,
} from '@/components/ui/sidebar'
import { ScanSearch } from 'lucide-react'
import { sidebarData } from './data/sidebar-data'
import { NavGroup } from './nav-group'

export function AppSidebar() {
  const { collapsible, variant } = useLayout()
  return (
    <Sidebar collapsible={collapsible} variant={variant}>
      <SidebarHeader>
        <div className='flex h-12 items-center gap-3 px-2 group-data-[collapsible=icon]:justify-center'>
          <div className='flex size-9 shrink-0 items-center justify-center rounded-xl bg-blue-600 text-white shadow-sm'><ScanSearch className='size-5' /></div>
          <div className='min-w-0 group-data-[collapsible=icon]:hidden'><p className='truncate text-sm font-semibold'>ArchSentinel AI</p><p className='truncate text-[11px] text-muted-foreground'>Architecture intelligence</p></div>
        </div>
      </SidebarHeader>
      <SidebarContent>
        {sidebarData.navGroups.map((props) => (
          <NavGroup key={props.title} {...props} />
        ))}
      </SidebarContent>
      <SidebarFooter>
        <div className='mx-2 mb-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3 group-data-[collapsible=icon]:hidden'><div className='flex items-center gap-2 text-xs font-medium text-emerald-800'><span className='size-2 rounded-full bg-emerald-500' />Local API ready</div><p className='mt-1 text-[10px] leading-4 text-emerald-700'>Static ingestion · no remote writes</p></div>
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>
  )
}
