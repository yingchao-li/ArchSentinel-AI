import { copyFile, mkdir, readFile } from 'node:fs/promises'
import { resolve } from 'node:path'

const source = resolve(process.argv[2] ?? '')
if (!process.argv[2]) throw new Error('Usage: node scripts/import-benchmark.mjs <export-directory>')

const summaryPath = resolve(source, 'benchmark-summary.json')
const summary = JSON.parse(await readFile(summaryPath, 'utf8'))
if (summary.is_fixture !== false) throw new Error('Refusing to publish fixture benchmark results')
if (!['completed', 'completed_with_errors'].includes(summary.status)) throw new Error('Benchmark export is not complete')
if (!summary.completed_evaluations) throw new Error('Benchmark export has no completed evaluations')

const destination = resolve('dist/benchmark')
await mkdir(destination, { recursive: true })
for (const file of ['benchmark-results.json', 'benchmark-summary.json', 'benchmark-report.html']) {
  await copyFile(resolve(source, file), resolve(destination, file))
}
console.log(`Imported real benchmark ${summary.run_id} for static publication.`)
