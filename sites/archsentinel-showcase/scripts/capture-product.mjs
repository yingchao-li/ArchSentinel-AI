import { mkdir } from 'node:fs/promises'
import { resolve } from 'node:path'
import { chromium } from '@playwright/test'

const baseUrl = 'http://127.0.0.1:4173'
const outputDirectory = resolve('dist/assets/screenshots')
await mkdir(outputDirectory, { recursive: true })

const browser = await chromium.launch({ headless: true })
const context = await browser.newContext({
  viewport: { width: 1440, height: 960 },
  deviceScaleFactor: 1,
  colorScheme: 'light',
  reducedMotion: 'reduce',
})
const page = await context.newPage()

async function prepare(path, landmark) {
  await page.goto(`${baseUrl}${path}`, { waitUntil: 'domcontentloaded' })
  await page.getByText(landmark, { exact: false }).first().waitFor({ state: 'visible' })
  await page.evaluate(async () => {
    await document.fonts.ready
    document.querySelectorAll('button[aria-label*="devtools" i], button[title*="devtools" i]').forEach((element) => element.remove())
  })
}

async function capture(name) {
  await page.screenshot({
    path: resolve(outputDirectory, `${name}.png`),
    type: 'png',
    fullPage: false,
  })
}

await prepare('/', 'Architecture intelligence, grounded in code')
await capture('overview-dashboard')

await prepare('/architecture', 'Architecture Explorer')
await page.getByText('Orders', { exact: true }).click()
await page.getByRole('heading', { name: 'Orders' }).waitFor({ state: 'visible' })
await page.locator('.monaco-editor').waitFor({ state: 'visible' })
await capture('architecture-explorer')

await prepare('/changes', 'Change Intelligence')
await page.getByText('Backward-incompatible inventory API change').waitFor({ state: 'visible' })
await page.locator('.monaco-diff-editor').waitFor({ state: 'visible' })
await capture('change-intelligence')

await prepare('/benchmarks', 'AI Benchmark Lab')
await page.getByText('Export results JSON', { exact: true }).waitFor({ state: 'visible' })
await page.evaluate(() => window.scrollTo(0, 630))
await page.waitForTimeout(250)
await capture('benchmark-lab')

await prepare('/adrs', 'Architecture Decision Studio')
await page.getByLabel('Title').waitFor({ state: 'visible' })
await capture('decision-studio')

await prepare('/reviews', 'Pull Request Review Center')
await page.getByText('Prepared review summary').waitFor({ state: 'visible' })
await capture('review-center')

await prepare('/reports', 'Reports & Documentation')
await page.getByText('Architecture change report').waitFor({ state: 'visible' })
await capture('reports-documentation')

await prepare('/demos', 'Flagship Demo Center')
await page.getByText('Breaking API change').waitFor({ state: 'visible' })
await capture('demo-center')

await browser.close()
console.log('Captured 8 verified ArchSentinel product screenshots.')
