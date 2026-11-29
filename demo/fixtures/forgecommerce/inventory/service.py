from erp.client import ERPClient


class InventoryService:
    def __init__(self, erp: ERPClient) -> None:
        self.erp = erp

    def reserve(self, sku: str, quantity: int) -> None:
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        self.erp.reserve_inventory(sku, quantity)

