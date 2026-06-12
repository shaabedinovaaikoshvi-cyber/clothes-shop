from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import Optional
from fastapi import HTTPException, status
from app.models.order import Order, OrderItem, OrderStatus
from app.models.cart import CartItem
from app.schemas.order import OrderCreate, OrderStatusUpdate


class OrderService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_orders(self, user_id: int, skip: int = 0, limit: int = 20) -> list[Order]:
        result = await self.db.execute(
            select(Order)
            .where(Order.user_id == user_id)
            .options(selectinload(Order.items))
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_all_orders(self, skip: int = 0, limit: int = 50) -> list[Order]:
        result = await self.db.execute(
            select(Order).options(selectinload(Order.items)).offset(skip).limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_id(self, order_id: int) -> Optional[Order]:
        result = await self.db.execute(
            select(Order).where(Order.id == order_id).options(selectinload(Order.items))
        )
        return result.scalar_one_or_none()

    async def create_from_cart(self, user_id: int, data: OrderCreate) -> Order:
        # Load cart items with products
        result = await self.db.execute(
            select(CartItem)
            .where(CartItem.user_id == user_id)
            .options(selectinload(CartItem.product))
        )
        cart_items = list(result.scalars().all())

        if not cart_items:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cart is empty",
            )

        total_price = 0.0
        order_items = []
        for cart_item in cart_items:
            product = cart_item.product
            if product.quantity < cart_item.quantity:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Insufficient stock for product '{product.name}'",
                )
            subtotal = product.price * cart_item.quantity
            total_price += subtotal
            order_items.append(
                OrderItem(
                    product_id=product.id,
                    product_name=product.name,
                    quantity=cart_item.quantity,
                    unit_price=product.price,
                )
            )
            # Decrease stock
            product.quantity -= cart_item.quantity

        order = Order(
            user_id=user_id,
            total_price=round(total_price, 2),
            shipping_address=data.shipping_address,
            notes=data.notes,
            items=order_items,
        )
        self.db.add(order)

        # Clear cart
        for cart_item in cart_items:
            await self.db.delete(cart_item)

        await self.db.flush()
        await self.db.refresh(order)
        return order

    async def update_status(self, order: Order, data: OrderStatusUpdate) -> Order:
        order.status = data.status
        await self.db.flush()
        await self.db.refresh(order)
        return order
