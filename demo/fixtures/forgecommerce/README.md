# ForgeCommerce deterministic fixture

This small repository is synthetic and is intentionally included for reproducible ArchSentinel demonstrations. It models Orders, Inventory, Pricing, Catalog, API, persistence, and ERP integration boundaries. It is not presented as analysis of an external ForgeCommerce repository.

`apps/api/archsentinel/seed.py` analyzes these files without executing them. The fixture contains two controlled regressions:

1. `api/orders.py` imports the low-level database adapter directly, violating `ARCH-DEP-002`.
2. `openapi/current.json` removes `GET /inventory/{sku}` and the `available` response field compared with `openapi/baseline.json`.

