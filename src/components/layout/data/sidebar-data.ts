import { BarChart3, BookOpenCheck, FileText, FlaskConical, GitCompareArrows, GitPullRequestArrow, LayoutDashboard, Network, PanelsTopLeft, ScanSearch, ShieldCheck } from 'lucide-react'
import { type SidebarData } from '../types'

export const sidebarData: SidebarData = {
  user: { name: 'Architecture reviewer', email: 'local workspace', avatar: '' },
  teams: [{ name: 'ArchSentinel AI', logo: ScanSearch, plan: 'Evidence workspace' }],
  navGroups: [
    { title: 'Workspace', items: [
      { title: 'Overview', url: '/', icon: LayoutDashboard },
      { title: 'Architecture Explorer', url: '/architecture', icon: Network },
      { title: 'Change Intelligence', url: '/changes', icon: GitCompareArrows, badge: '3' },
      { title: 'AI Benchmark Lab', url: '/benchmarks', icon: BarChart3 },
    ] },
    { title: 'Governance', items: [
      { title: 'Decision Studio', url: '/adrs', icon: BookOpenCheck },
      { title: 'PR Review Center', url: '/reviews', icon: GitPullRequestArrow },
      { title: 'Reports & Docs', url: '/reports', icon: FileText },
    ] },
    { title: 'Walkthroughs', items: [
      { title: 'Demo Center', url: '/demos', icon: PanelsTopLeft, badge: '3' },
    ] },
    { title: 'System', items: [
      { title: 'Static analysis only', url: '/architecture', icon: ShieldCheck },
      { title: 'Fixture repository', url: '/demos', icon: FlaskConical },
    ] },
  ],
}
