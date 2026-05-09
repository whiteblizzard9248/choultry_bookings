# app/services/customer_service.py

from sqlalchemy import select, func, or_
from app.models.customer import Customer


class CustomerService:

    @staticmethod
    async def create(db, payload):
        customer = Customer(**payload.model_dump())

        db.add(customer)
        await db.commit()
        await db.refresh(customer)

        return customer

    @staticmethod
    async def get(db, customer_id: int):
        return await db.get(Customer, customer_id)

    @staticmethod
    async def update(db, customer, payload):

        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(customer, key, value)

        await db.commit()
        await db.refresh(customer)

        return customer

    @staticmethod
    async def delete(db, customer):
        await db.delete(customer)
        await db.commit()

    @staticmethod
    async def list(
        db,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
    ):

        query = select(Customer)

        if search:
            query = query.where(
                or_(
                    Customer.fullname.ilike(f"%{search}%"),
                    Customer.phone.ilike(f"%{search}%"),
                    Customer.email.ilike(f"%{search}%"),
                )
            )

        total = (
            await db.execute(
                select(func.count()).select_from(query.subquery())
            )
        ).scalar()

        result = await db.execute(
            query.limit(limit).offset(offset)
        )

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "items": result.scalars().all()
        }