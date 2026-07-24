from __future__ import annotations

from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.models import Product
from app.infrastructure.repositories.product_repo import ProductRepository


class ProductService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.products = ProductRepository(session)

    async def list_active(self) -> list[Product]:
        return await self.products.list_active()

    async def list_all(self) -> list[Product]:
        return await self.products.list_all()

    async def get(self, product_id: int) -> Product | None:
        return await self.products.get_by_id(product_id)

    async def create(self, name: str, diamonds: int, price: Decimal) -> Product:
        return await self.products.create(name=name, diamonds=diamonds, price=price)

    async def update_price(self, product_id: int, price: Decimal) -> Product | None:
        return await self.products.update_price(product_id, price)

    async def toggle_active(self, product_id: int) -> Product | None:
        return await self.products.toggle_active(product_id)

    async def delete(self, product_id: int) -> bool:
        return await self.products.delete(product_id)
