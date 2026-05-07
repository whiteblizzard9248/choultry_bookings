from fastapi import FastAPI
from app.api import availability, booking, customer, hall, time_slot

app = FastAPI(title="Choultry Booking API")

app.include_router(booking.router)
app.include_router(availability.router)
app.include_router(hall.router)
app.include_router(customer.router)
app.include_router(time_slot.router)

@app.get("/")
async def root():
    return {"status": "ok"}