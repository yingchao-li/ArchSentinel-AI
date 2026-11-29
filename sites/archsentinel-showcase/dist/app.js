const demos = {
  api: {
    rule: 'ARCH-API-001',
    title: 'Backward-incompatible inventory API change',
    summary: 'A structural comparison identifies a removed endpoint, a removed response field, and a newly required request header.',
    evidence: 'Evidence: openapi/baseline.json + openapi/current.json',
    status: '3 incompatible changes',
    visual: `<div><small>Baseline · v1.0</small><code>GET /inventory/{sku}</code><code>available: integer</code><code>POST /orders</code></div><div class="change-marker"><i></i><i></i><i></i></div><div><small>Current · v2.0</small><code class="removed">endpoint removed</code><code class="removed">field removed</code><code class="added">+ tenant: required</code></div>`
  },
  drift: {
    rule: 'ARCH-DEP-002',
    title: 'API bypasses the domain persistence boundary',
    summary: 'Static Python analysis finds a newly introduced API-to-persistence import that violates a configured module-boundary rule.',
    evidence: 'Evidence: api/orders.py:2 + dependency-rules.json',
    status: 'Forbidden edge verified',
    visual: `<div><small>Declared boundary</small><code>API → Domain ports</code><code>Domain → Adapters</code><code>API ⇥ Persistence</code></div><div class="change-marker"><i></i><i></i><i></i></div><div><small>Extracted edge</small><code>from orders.service</code><code class="removed">from persistence.database</code><code class="added">Python AST · line 2</code></div>`
  },
  reliability: {
    rule: 'ARCH-REL-001',
    title: 'ERP timeout rollback test failed',
    summary: 'An ingested targeted test result links a failed compensation assertion to the Inventory and ERP modules in the evidence graph.',
    evidence: 'Evidence: tests/inventory_failure.txt + inventory/service.py',
    status: 'Test failure linked',
    visual: `<div><small>Expected behavior</small><code>reserve inventory</code><code>ERP timeout</code><code>rollback local state</code></div><div class="change-marker"><i></i><i></i><i></i></div><div><small>Observed test</small><code>ERP timeout raised</code><code class="removed">reservation remained</code><code class="added">37 ms · failed</code></div>`
  }
}

document.querySelectorAll('.demo-tab').forEach((tab) => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.demo-tab').forEach((item) => {
      item.classList.remove('active')
      item.setAttribute('aria-selected', 'false')
    })
    tab.classList.add('active')
    tab.setAttribute('aria-selected', 'true')
    const demo = demos[tab.dataset.demo]
    document.querySelector('#demo-rule').textContent = demo.rule
    document.querySelector('#demo-title').textContent = demo.title
    document.querySelector('#demo-summary').textContent = demo.summary
    document.querySelector('#demo-evidence').textContent = demo.evidence
    document.querySelector('#demo-status').textContent = demo.status
    document.querySelector('#demo-visual').innerHTML = demo.visual
  })
})

const menuButton = document.querySelector('.menu-button')
const navLinks = document.querySelector('.nav-links')
menuButton.addEventListener('click', () => {
  const open = navLinks.classList.toggle('open')
  menuButton.setAttribute('aria-expanded', String(open))
})
navLinks.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => {
  navLinks.classList.remove('open')
  menuButton.setAttribute('aria-expanded', 'false')
}))

const lightbox = document.querySelector('#screenshot-lightbox')
const lightboxImage = document.querySelector('#lightbox-image')
const lightboxTitle = document.querySelector('#lightbox-title')
let lightboxTrigger = null

const closeLightbox = () => {
  lightbox.classList.remove('open')
  lightbox.setAttribute('aria-hidden', 'true')
  document.body.classList.remove('lightbox-open')
  lightboxImage.src = ''
  lightboxTrigger?.focus()
}

document.querySelectorAll('[data-screenshot]').forEach((button) => {
  button.addEventListener('click', () => {
    lightboxTrigger = button
    lightboxImage.src = button.dataset.screenshot
    lightboxImage.alt = button.querySelector('img').alt
    lightboxTitle.textContent = button.dataset.title
    lightbox.classList.add('open')
    lightbox.setAttribute('aria-hidden', 'false')
    document.body.classList.add('lightbox-open')
    lightbox.querySelector('[data-lightbox-close]:last-child')?.focus()
  })
})

lightbox.querySelectorAll('[data-lightbox-close]').forEach((element) => element.addEventListener('click', closeLightbox))
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && lightbox.classList.contains('open')) closeLightbox()
})

const observer = new IntersectionObserver((entries) => {
  entries.forEach((entry) => {
    if (entry.isIntersecting) {
      entry.target.classList.add('visible')
      observer.unobserve(entry.target)
    }
  })
}, { threshold: 0.12 })

document.querySelectorAll('.reveal').forEach((element) => observer.observe(element))

const escapeHTML = (value) => String(value)
  .replaceAll('&', '&amp;')
  .replaceAll('<', '&lt;')
  .replaceAll('>', '&gt;')
  .replaceAll('"', '&quot;')

const metricPercent = (value) => value == null ? 'N/A' : `${(value * 100).toFixed(1)}%`

fetch('./benchmark/benchmark-summary.json')
  .then((response) => response.ok ? response.json() : Promise.reject(new Error('No published benchmark')))
  .then((summary) => {
    if (summary.is_fixture !== false || !Array.isArray(summary.comparisons) || !summary.comparisons.length) return
    const section = document.querySelector('#real-benchmark')
    section.hidden = false
    document.querySelector('#benchmark-intro').textContent = `${summary.completed_evaluations}/${summary.total_evaluations} persisted evaluations from ${summary.configuration.case_ids.length} scenarios. Recorded cost: $${Number(summary.recorded_cost_usd || 0).toFixed(4)}.`
    document.querySelector('#benchmark-facts').innerHTML = [
      [summary.completed_evaluations, 'completed evaluations'],
      [summary.configuration.case_ids.length, 'benchmark scenarios'],
      [summary.comparisons.length, 'model / strategy profiles'],
      [`$${Number(summary.recorded_cost_usd || 0).toFixed(4)}`, 'recorded API cost'],
    ].map(([value, label]) => `<div class="benchmark-fact"><strong>${escapeHTML(value)}</strong><span>${escapeHTML(label)}</span></div>`).join('')
    document.querySelector('#benchmark-comparisons').innerHTML = summary.comparisons.map((item) => `<article class="benchmark-comparison"><small>${escapeHTML(item.model_id)} · ${escapeHTML(item.strategy.replaceAll('_', ' '))}</small><h3>F1 ${metricPercent(item.f1)}</h3><div class="benchmark-bar"><span style="width:${Number(item.f1 || 0) * 100}%"></span></div><dl><div><dt>Precision</dt><dd>${metricPercent(item.precision)}</dd></div><div><dt>Recall</dt><dd>${metricPercent(item.recall)}</dd></div><div><dt>Citation validity</dt><dd>${metricPercent(item.citation_validity)}</dd></div><div><dt>Unsupported claims</dt><dd>${metricPercent(item.unsupported_claim_rate)}</dd></div></dl></article>`).join('')
    document.querySelector('#benchmark-methodology').innerHTML = summary.methodology.map((item) => `<li>${escapeHTML(item)}</li>`).join('')
    document.querySelector('#benchmark-limitations').innerHTML = summary.limitations.map((item) => `<li>${escapeHTML(item)}</li>`).join('')
    document.querySelector('.benchmark-report-link').href = './benchmark/benchmark-report.html'
    section.querySelectorAll('.reveal').forEach((element) => observer.observe(element))
  })
  .catch(() => {})
