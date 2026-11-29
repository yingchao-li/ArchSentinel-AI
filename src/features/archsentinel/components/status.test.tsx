import { describe, expect, it } from 'vitest'
import { render } from 'vitest-browser-react'
import { FixtureBadge, SeverityBadge, VerificationBadge } from './status'

describe('architecture evidence status', () => {
  it('keeps deterministic and AI statuses visibly distinct', async () => {
    const { getByText } = await render(
      <div>
        <VerificationBadge status='verified' />
        <VerificationBadge status='ai_recommendation' />
        <FixtureBadge />
        <SeverityBadge severity='critical' />
      </div>
    )

    await expect.element(getByText('Verified evidence')).toBeInTheDocument()
    await expect.element(getByText('AI recommendation')).toBeInTheDocument()
    await expect.element(getByText('Fixture result')).toBeInTheDocument()
    await expect.element(getByText('critical')).toBeInTheDocument()
  })
})
