from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from app.models.category import Category
from app.schemas.category import CategoryCreate, CategoryUpdate
from app.utils.slugify import slugify


class CategoryService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all(self, skip: int = 0, limit: int = 100) -> list[Category]:
        result = await self.db.execute(select(Category).offset(skip).limit(limit))
        return list(result.scalars().all())

    async def get_by_id(self, category_id: int) -> Optional[Category]:
        result = await self.db.execute(select(Category).where(Category.id == category_id))
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Optional[Category]:
        result = await self.db.execute(select(Category).where(Category.slug == slug))
        return result.scalar_one_or_none()

    async def create(self, data: CategoryCreate) -> Category:
        slug = slugify(data.name)
        # ensure unique slug
        existing = await self.get_by_slug(slug)
        if existing:
            slug = f"{slug}-{existing.id + 1}"
        category = Category(name=data.name, description=data.description, slug=slug)
        self.db.add(category)
        await self.db.flush()
        await self.db.refresh(category)
        return category

    async def update(self, category: Category, data: CategoryUpdate) -> Category:
        if data.name is not None:
            category.name = data.name
            category.slug = slugify(data.name)
        if data.description is not None:
            category.description = data.description
        await self.db.flush()
        await self.db.refresh(category)
        return category

    async def delete(self, category: Category) -> None:
        await self.db.delete(category)
        await self.db.flush()
