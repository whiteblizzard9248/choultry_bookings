from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import aadhaar, availability, booking, customer, hall, time_slot

app = FastAPI(title="Choultry Booking API")

app.include_router(booking.router)
app.include_router(availability.router)
app.include_router(hall.router)
app.include_router(customer.router)
app.include_router(time_slot.router)
app.include_router(aadhaar.router)

app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/")
async def root():
    return {"status": "ok"}