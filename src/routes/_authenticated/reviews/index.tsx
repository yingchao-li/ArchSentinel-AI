import { createFileRoute } from '@tanstack/react-router'
import { ReviewCenter } from '@/features/archsentinel/review-center'

export const Route = createFileRoute('/_authenticated/reviews/')({ component: ReviewCenter })

