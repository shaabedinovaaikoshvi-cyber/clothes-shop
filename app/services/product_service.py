from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import Optional
from app.models.product import Product
from app.schemas.product import ProductCreate, ProductUpdate, ProductFilter


class ProductService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all(
        self,
        filters: ProductFilter,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Product]:
        query = select(Product)
        conditions = []

        if filters.category_id is not None:
            conditions.append(Product.category_id == filters.category_id)
        if filters.min_price is not None:
            conditions.append(Product.price >= filters.min_price)
        if filters.max_price is not None:
            conditions.append(Product.price <= filters.max_price)
        if filters.size is not None:
            conditions.append(Product.size == filters.size)
        if filters.color is not None:
            conditions.append(Product.color.ilike(f"%{filters.color}%"))
        if filters.search is not None:
            conditions.append(Product.name.ilike(f"%{filters.search}%"))

        if conditions:
            query = query.where(and_(*conditions))

        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_by_id(self, product_id: int) -> Optional[Product]:
        result = await self.db.execute(select(Product).where(Product.id == product_id))
        return result.scalar_one_or_none()

    async def create(self, data: ProductCreate) -> Product:
        product = Product(**data.model_dump())
        self.db.add(product)
        await self.db.flush()
        await self.db.refresh(product)
        return product

    async def update(self, product: Product, data: ProductUpdate) -> Product:
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(product, field, value)
        await self.db.flush()
        await self.db.refresh(product)
        return product

    async def delete(self, product: Product) -> None:
        await self.db.delete(product)
        await self.db.flush()
