from inventory.service import InventoryService
from pricing.service import PricingService


class OrderService:
    def __init__(self, inventory: InventoryService, pricing: PricingService) -> None:
        self.inventory = inventory
        self.pricing = pricing

    def place_order(self, sku: str, quantity: int) -> dict[str, object]:
        self.inventory.reserve(sku, quantity)
        return {"sku": sku, "quantity": quantity, "unit_price": self.pricing.price_for(sku)}

