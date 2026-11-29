import { createFileRoute } from '@tanstack/react-router'
import { ArchitectureExplorer } from '@/features/archsentinel/architecture-explorer'

export const Route = createFileRoute('/_authenticated/architecture/')({ component: ArchitectureExplorer })

