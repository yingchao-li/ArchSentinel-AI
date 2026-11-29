import { createFileRoute } from '@tanstack/react-router'
import { DemoCenter } from '@/features/archsentinel/demo-center'

export const Route = createFileRoute('/_authenticated/demos/')({ component: DemoCenter })

