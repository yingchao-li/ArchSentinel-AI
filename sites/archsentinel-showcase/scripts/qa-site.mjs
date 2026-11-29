import { chromium } from '@playwright/test'

const browser = await chromium.launch({ headless: true })
const failures = []

for (const viewport of [
  { name: 'desktop', width: 1440, height: 960 },
  { name: 'mobile', width: 390, height: 844 },
]) {
  const page = await browser.newPage({ viewport, reducedMotion: 'reduce' })
  page.on('console', (message) => {
    if (message.type() === 'error') failures.push(`${viewport.name} console: ${message.text()}`)
  })
  page.on('pageerror', (error) => failures.push(`${viewport.name} page: ${error.message}`))

  await page.goto('http://127.0.0.1:4188/', { waitUntil: 'networkidle' })
  await page.locator('#product-tour').scrollIntoViewIfNeeded()
  await page.getByRole('heading', { name: 'Eight workflows, shown in the running product.' }).waitFor()

  const dimensions = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
  }))
  if (dimensions.scrollWidth !== dimensions.clientWidth) {
    failures.push(`${viewport.name} horizontal overflow: ${JSON.stringify(dimensions)}`)
  }

  await page.locator('[data-title="Architecture Explorer"]').click()
  await page.locator('#screenshot-lightbox.open').waitFor()
  await page.getByRole('button', { name: 'Close screenshot' }).click()
  await page.locator('#screenshot-lightbox.open').waitFor({ state: 'detached' }).catch(async () => {
    if (await page.locator('#screenshot-lightbox').evaluate((element) => element.classList.contains('open'))) {
      failures.push(`${viewport.name} lightbox did not close`)
    }
  })

  await page.screenshot({ path: `/tmp/archsentinel-site-${viewport.name}.png`, fullPage: false })
  await page.close()
}

await browser.close()

if (failures.length) {
  console.error(failures.join('\n'))
  process.exit(1)
}

console.log('QA passed: desktop + mobile, no overflow, lightbox opens and closes, no browser errors.')
