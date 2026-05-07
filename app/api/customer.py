# app/api/routes/customer.py

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.customer import CustomerCreate, CustomerResponse, CustomerUpdate
from app.schemas.pagination import PaginatedResponse
from app.services.customer_service import CustomerService

router = APIRouter(prefix="/customers", tags=["Customers"])


@router.post("/", response_model=CustomerResponse)
async def create_customer(
    payload: CustomerCreate,
    db: AsyncSession = Depends(get_db),
):
    return await CustomerService.create(db, payload)


@router.get("/", response_model=PaginatedResponse[CustomerResponse])
async def list_customers(
    db: AsyncSession = Depends(get_db),
    limit: int = Query(20, le=100),
    offset: int = Query(0),
    search: str | None = None,
    min_capacity: int | None = None,
):
    return await CustomerService.list(
        db,
        limit=limit,
        offset=offset,
        search=search,
    )


@router.get("/{customer_id}", response_model=CustomerResponse)
async def get_customer(
    customer_id: int,
    db: AsyncSession = Depends(get_db),
):
    customer = await CustomerService.get(db, customer_id)

    if not customer:
        raise HTTPException(404, "Customer not found")

    return customer


@router.put("/{customer_id}", response_model=CustomerResponse)
async def update_customer(
    customer_id: int,
    payload: CustomerUpdate,
    db: AsyncSession = Depends(get_db),
):
    customer = await CustomerService.get(db, customer_id)

    if not customer:
        raise HTTPException(404, "Customer not found")

    return await CustomerService.update(db, customer, payload)


@router.delete("/{customer_id}")
async def delete_customer(
    customer_id: int,
    db: AsyncSession = Depends(get_db),
):
    customer = await CustomerService.get(db, customer_id)

    if not customer:
        raise HTTPException(404, "Customer not found")

    await CustomerService.delete(db, customer)

    return {"message": "Customer deleted"}