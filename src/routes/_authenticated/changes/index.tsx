import { createFileRoute } from '@tanstack/react-router'
import { ChangeIntelligence } from '@/features/archsentinel/change-intelligence'

export const Route = createFileRoute('/_authenticated/changes/')({ component: ChangeIntelligence })

