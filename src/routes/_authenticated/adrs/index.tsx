import { createFileRoute } from '@tanstack/react-router'
import { DecisionStudio } from '@/features/archsentinel/decision-studio'

export const Route = createFileRoute('/_authenticated/adrs/')({ component: DecisionStudio })

