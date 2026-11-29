class PricingService:
    def price_for(self, sku: str) -> int:
        return 1200 if sku.startswith("IND-") else 1500

