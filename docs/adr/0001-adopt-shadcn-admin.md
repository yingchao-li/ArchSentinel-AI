# ADR-0001: Adopt shadcn-admin as the web foundation

- Status: Accepted
- Date: 2026-11-29

## Context

The mission requires a polished light enterprise workbench and explicitly asks to inspect and reuse `satnaing/shadcn-admin`.

## Decision

Adopt the project at commit `140cb95695a54563944eece88b106015e1d71e54`. Reuse its responsive sidebar, authenticated layout, UI primitives, TanStack routing/query setup, forms, tables, and build/test configuration. Replace the sample commerce content with ArchSentinel domain pages and force the theme to light.

## Consequences

The product inherits mature accessibility and responsive patterns while carrying the upstream MIT notice. Some unused sample routes remain in the source tree but are removed from primary navigation. Monaco, React Flow, and Dagre add purposeful bundle weight to flagship evidence interfaces; route-level splitting keeps them out of unrelated pages.

