import { expect, test } from '@playwright/test'

test('architecture evidence workflow remains navigable', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Architecture intelligence, grounded in code' })).toBeVisible()
  await expect(page.getByText('Connected repositories')).toBeVisible()

  await page.getByRole('link', { name: 'Architecture Explorer' }).first().click()
  await expect(page.getByTestId('architecture-graph')).toBeVisible()
  await page.getByText('Orders', { exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Orders' })).toBeVisible()

  await page.getByRole('link', { name: 'Change Intelligence' }).first().click()
  await expect(page.getByText('Backward-incompatible inventory API change')).toBeVisible()
  await expect(page.getByText('Verified evidence').first()).toBeVisible()

  await page.getByRole('link', { name: 'AI Benchmark Lab' }).first().click()
  await expect(page.getByText('DeepSeek V4.1 Flash')).toBeVisible()
  await expect(page.getByText('8 requests · direct + grounded')).toBeVisible()
  await page.getByRole('button', { name: 'Calculate preflight' }).click()
  await expect(page.getByText(/maximum estimate/)).toBeVisible()
  await expect(page.getByRole('button', { name: 'Run paid experiment' })).toBeDisabled()
  await expect(page.getByText(/Persisted evaluations|Fixture result/).first()).toBeVisible()

  await page.getByRole('link', { name: 'Decision Studio' }).first().click()
  await expect(page.getByLabel('Title')).toHaveValue('Protect the order domain from infrastructure adapters')

  await page.getByRole('link', { name: 'Reports & Docs' }).first().click()
  const download = page.waitForEvent('download')
  await page.getByRole('link', { name: 'Export Markdown' }).click()
  await expect((await download).suggestedFilename()).toBe('archsentinel-report.md')
})

test('benchmark lab remains responsive without starting paid requests', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/benchmarks')
  await expect(page.getByRole('heading', { name: 'AI Benchmark Lab' })).toBeVisible()
  await expect(page.getByText('Fixture mode · no API key')).toBeVisible()
  await expect(page.getByText('2-case smoke test')).toBeVisible()
  const dimensions = await page.evaluate(() => ({
    clientWidth: document.documentElement.clientWidth,
    scrollWidth: document.documentElement.scrollWidth,
  }))
  expect(dimensions.scrollWidth).toBe(dimensions.clientWidth)
})

