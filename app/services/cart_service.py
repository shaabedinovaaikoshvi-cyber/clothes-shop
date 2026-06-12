from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload
from typing import Optional
from fastapi import HTTPException, status
from app.models.cart import CartItem
from app.models.product import Product
from app.schemas.cart import CartItemCreate, CartResponse, CartItemResponse


class CartService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_cart(self, user_id: int) -> CartResponse:
        result = await self.db.execute(
            select(CartItem)
            .where(CartItem.user_id == user_id)
            .options(selectinload(CartItem.product))
        )
        items = list(result.scalars().all())
        total_price = sum(item.product.price * item.quantity for item in items)
        total_items = sum(item.quantity for item in items)
        return CartResponse(
            items=[CartItemResponse.model_validate(item) for item in items],
            total_price=round(total_price, 2),
            total_items=total_items,
        )

    async def add_item(self, user_id: int, data: CartItemCreate) -> CartItem:
        # Check product exists and has stock
        result = await self.db.execute(select(Product).where(Product.id == data.product_id))
        product = result.scalar_one_or_none()
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
        if product.quantity < data.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Only {product.quantity} items in stock",
            )

        # Check if already in cart
        result = await self.db.execute(
            select(CartItem).where(
                CartItem.user_id == user_id, CartItem.product_id == data.product_id
            )
        )
        existing = result.scalar_one_or_none()
        if existing:
            existing.quantity += data.quantity
            await self.db.flush()
            await self.db.refresh(existing)
            return existing

        item = CartItem(user_id=user_id, product_id=data.product_id, quantity=data.quantity)
        self.db.add(item)
        await self.db.flush()
        await self.db.refresh(item)
        return item

    async def remove_item(self, user_id: int, item_id: int) -> None:
        result = await self.db.execute(
            select(CartItem).where(CartItem.id == item_id, CartItem.user_id == user_id)
        )
        item = result.scalar_one_or_none()
        if not item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found")
        await self.db.delete(item)
        await self.db.flush()

    async def clear_cart(self, user_id: int) -> None:
        await self.db.execute(delete(CartItem).where(CartItem.user_id == user_id))
        await self.db.flush()
