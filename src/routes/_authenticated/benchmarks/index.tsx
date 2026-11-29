import { createFileRoute } from '@tanstack/react-router'
import { BenchmarkLab } from '@/features/archsentinel/benchmark-lab'

export const Route = createFileRoute('/_authenticated/benchmarks/')({ component: BenchmarkLab })

