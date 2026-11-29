from orders.service import OrderService
from persistence.database import OrderDatabase


def create_order(service: OrderService, database: OrderDatabase, sku: str, quantity: int):
    """Controlled drift: API layer reaches through to persistence for the demo rule."""
    order = service.place_order(sku, quantity)
    database.save(order)
    return order

