# tests/test_booking.py

import pytest


@pytest.mark.asyncio
async def test_create_booking(client):

    payload = {
        "customer_id": 1,
        "booking_type": "other",
        "hall_id": 1,
        "time_slot_id": 1,
        "dates": ["2026-05-10"],
        "persons": []
    }

    res = await client.post("/bookings/", json=payload)

    assert res.status_code == 200
    data = res.json()

    assert "id" in data


@pytest.mark.asyncio
async def test_update_booking(client):

    create_payload = {
        "customer_id": 1,
        "booking_type": "other",
        "hall_id": 1,
        "time_slot_id": 1,
        "dates": ["2026-05-10"],
        "persons": []
    }

    res = await client.post("/bookings/", json=create_payload)
    booking_id = res.json()["id"]

    update_payload = {
        "booking_type": "other",
        "hall_id": 1,
        "time_slot_id": 2,
        "dates": ["2026-05-11"]
    }

    res = await client.put(f"/bookings/{booking_id}", json=update_payload)

    assert res.status_code == 200


@pytest.mark.asyncio
async def test_confirm_cancel_booking(client):

    payload = {
        "customer_id": 1,
        "booking_type": "other",
        "hall_id": 1,
        "time_slot_id": 1,
        "dates": ["2026-05-10"],
        "persons": []
    }

    res = await client.post("/bookings/", json=payload)
    booking_id = res.json()["id"]

    # confirm
    res = await client.post(f"/bookings/{booking_id}/confirm")
    assert res.status_code == 200

    # cancel
    res = await client.post(f"/bookings/{booking_id}/cancel")
    assert res.status_code == 200


@pytest.mark.asyncio
async def test_list_bookings(client):

    res = await client.get("/bookings?limit=10&offset=0")

    assert res.status_code == 200
    data = res.json()

    assert "items" in data
    assert "total" in data