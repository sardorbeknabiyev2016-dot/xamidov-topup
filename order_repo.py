from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.models import Product


class ProductRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, product_id: int) -> Product | None:
        return await self.session.get(Product, product_id)

    async def list_active(self) -> list[Product]:
        stmt = (
            select(Product)
            .where(Product.is_active.is_(True))
            .order_by(Product.sort_order.asc(), Product.price.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_all(self) -> list[Product]:
        stmt = select(Product).order_by(Product.sort_order.asc(), Product.id.asc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create(self, name: str, diamonds: int, price: Decimal, sort_order: int = 0) -> Product:
        product = Product(name=name, diamonds=diamonds, price=price, sort_order=sort_order)
        self.session.add(product)
        await self.session.flush()
        return product

    async def update_price(self, product_id: int, price: Decimal) -> Product | None:
        product = await self.get_by_id(product_id)
        if product:
            product.price = price
            await self.session.flush()
        return product

    async def update(
        self,
        product_id: int,
        name: str | None = None,
        diamonds: int | None = None,
        price: Decimal | None = None,
    ) -> Product | None:
        product = await self.get_by_id(product_id)
        if not product:
            return None
        if name is not None:
            product.name = name
        if diamonds is not None:
            product.diamonds = diamonds
        if price is not None:
            product.price = price
        await self.session.flush()
        return product

    async def toggle_active(self, product_id: int) -> Product | None:
        product = await self.get_by_id(product_id)
        if product:
            product.is_active = not product.is_active
            await self.session.flush()
        return product

    async def delete(self, product_id: int) -> bool:
        product = await self.get_by_id(product_id)
        if not product:
            return False
        await self.session.delete(product)
        await self.session.flush()
        return True
