class CatalogService:
    def describe(self, sku: str) -> dict[str, str]:
        return {"sku": sku, "name": f"Industrial component {sku}"}

