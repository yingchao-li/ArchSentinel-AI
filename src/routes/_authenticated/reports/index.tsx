import { createFileRoute } from '@tanstack/react-router'
import { Reports } from '@/features/archsentinel/reports'

export const Route = createFileRoute('/_authenticated/reports/')({ component: Reports })

