import { useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import dagre from '@dagrejs/dagre'
import { Background, Controls, MiniMap, ReactFlow, type Edge, type Node } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { Braces, ExternalLink, Filter, Search } from 'lucide-react'
import Editor from '@monaco-editor/react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { PageShell } from './components/page-shell'
import { queries } from './api'
import type { GraphNode } from './types'

const nodeColors: Record<string, string> = {
  module: '#2563eb', file: '#64748b', function: '#8b5cf6', class: '#7c3aed', export: '#6366f1', api_endpoint: '#d97706', external_integration: '#dc2626',
}

function layout(nodes: Node[], edges: Edge[]) {
  const graph = new dagre.graphlib.Graph().setDefaultEdgeLabel(() => ({}))
  graph.setGraph({ rankdir: 'LR', ranksep: 80, nodesep: 30 })
  nodes.forEach((node) => graph.setNode(node.id, { width: 180, height: 56 }))
  edges.forEach((edge) => graph.setEdge(edge.source, edge.target))
  dagre.layout(graph)
  return nodes.map((node) => {
    const point = graph.node(node.id)
    return { ...node, position: { x: point.x - 90, y: point.y - 28 } }
  })
}

export function ArchitectureExplorer() {
  const [selected, setSelected] = useState<GraphNode | null>(null)
  const [query, setQuery] = useState('')
  const [modulesOnly, setModulesOnly] = useState(true)
  const repositories = useQuery({ queryKey: ['repositories'], queryFn: queries.repositories })
  const repository = repositories.data?.[0]
  const graph = useQuery({ queryKey: ['graph', repository?.id], queryFn: () => queries.graph(repository!.id), enabled: Boolean(repository) })
  const source = useQuery({ queryKey: ['source', repository?.id, selected?.source_path], queryFn: () => queries.source(repository!.id, selected!.source_path!), enabled: Boolean(repository && selected?.source_path) })

  const rendered = useMemo(() => {
    const visible = (graph.data?.nodes ?? []).filter((item) => (!modulesOnly || ['module', 'api_endpoint', 'external_integration'].includes(item.kind)) && item.label.toLowerCase().includes(query.toLowerCase()))
    const ids = new Set(visible.map((item) => item.id))
    const nodes: Node[] = visible.map((item) => ({ id: item.id, data: { label: item.label }, position: { x: 0, y: 0 }, style: { border: `1px solid ${nodeColors[item.kind] ?? '#94a3b8'}`, borderLeft: `5px solid ${nodeColors[item.kind] ?? '#94a3b8'}`, borderRadius: 10, background: '#fff', color: '#0f172a', fontSize: 12, fontWeight: 600, boxShadow: '0 3px 10px rgb(15 23 42 / 0.06)' } }))
    const edges: Edge[] = (graph.data?.edges ?? []).filter((edge) => ids.has(edge.source) && ids.has(edge.target)).map((edge) => ({ id: edge.id, source: edge.source, target: edge.target, label: edge.relationship, type: 'smoothstep', animated: false, style: { stroke: '#94a3b8' }, labelStyle: { fontSize: 9, fill: '#64748b' } }))
    return { nodes: layout(nodes, edges), edges }
  }, [graph.data, modulesOnly, query])

  return (
    <PageShell title='Architecture Explorer' description='Interactive evidence graph extracted from source imports, OpenAPI records, and configured integration boundaries.' actions={<Badge variant='outline' className='rounded-full'>{repository?.analyzed_commit ?? 'Loading commit…'}</Badge>}>
      <Card className='overflow-hidden shadow-sm'>
        <div className='flex flex-col gap-3 border-b bg-slate-50/60 p-3 sm:flex-row sm:items-center'>
          <div className='relative flex-1'><Search className='absolute start-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground' /><Input value={query} onChange={(event) => setQuery(event.target.value)} className='bg-white ps-9' placeholder='Search components…' /></div>
          <Button variant={modulesOnly ? 'default' : 'outline'} onClick={() => setModulesOnly((value) => !value)}><Filter className='me-2 size-4' />{modulesOnly ? 'Components only' : 'All evidence'}</Button>
          <div className='text-xs text-muted-foreground'>{rendered.nodes.length} nodes · {rendered.edges.length} supported edges</div>
        </div>
        <CardContent className='grid min-h-[650px] p-0 xl:grid-cols-[1fr_360px]'>
          <div className='h-[650px] border-e bg-slate-50/50' data-testid='architecture-graph'>
            <ReactFlow nodes={rendered.nodes} edges={rendered.edges} fitView onNodeClick={(_, node) => setSelected(graph.data?.nodes.find((item) => item.id === node.id) ?? null)}>
              <Background color='#cbd5e1' gap={24} size={1} /><MiniMap pannable zoomable nodeColor={(node) => String(node.style?.borderLeft).split(' ')[2] || '#2563eb'} /><Controls />
            </ReactFlow>
          </div>
          <aside className='flex min-h-0 flex-col bg-white'>
            {selected ? <>
              <div className='border-b p-5'><div className='flex items-center justify-between'><Badge variant='outline' className='capitalize'>{selected.kind.replace('_', ' ')}</Badge><span className='text-xs text-muted-foreground'>{selected.extraction_method}</span></div><h2 className='mt-3 text-lg font-semibold'>{selected.label}</h2><p className='mt-1 break-all text-xs text-muted-foreground'>{selected.source_path ?? 'No source path'}</p></div>
              <div className='space-y-4 p-5'><div><p className='mb-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground'>Evidence</p><div className='rounded-lg border bg-slate-50 p-3 text-xs'><div className='flex gap-2'><Braces className='size-4 text-blue-600' /><div><p className='font-medium'>{selected.source_path}</p><p className='mt-1 text-muted-foreground'>{selected.line_start ? `Line ${selected.line_start}` : 'File-level evidence'}</p></div></div></div></div><Button variant='outline' size='sm' className='w-full'><ExternalLink className='me-2 size-4' />Inspect upstream impact</Button></div>
              {source.data && <div className='mt-auto border-t'><Editor height='300px' language={selected.source_path?.endsWith('.py') ? 'python' : 'typescript'} value={source.data.content} options={{ readOnly: true, minimap: { enabled: false }, fontSize: 11, lineNumbers: 'on', scrollBeyondLastLine: false }} /></div>}
            </> : <div className='flex h-full flex-col items-center justify-center p-8 text-center'><div className='flex size-12 items-center justify-center rounded-xl bg-blue-50'><Braces className='size-5 text-blue-700' /></div><h2 className='mt-4 font-semibold'>Select a graph node</h2><p className='mt-2 text-sm leading-6 text-muted-foreground'>Choose a module or evidence node to inspect its extraction method and source content.</p></div>}
          </aside>
        </CardContent>
      </Card>
    </PageShell>
  )
}

