# tests/test_aadhaar.py

import pytest


@pytest.mark.asyncio
async def test_aadhaar_job(client, monkeypatch):

    # mock extractor
    def mock_extract(file_path):
        return {
            "Aadhaar_Number": "123412341234",
            "Name": "Test User"
        }

    monkeypatch.setattr(
        "app.jobs.aadhaar_process.extract_aadhaar_data",
        mock_extract
    )

    # create booking first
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

    # simulate async trigger (no file upload for now)
    # you can extend this once file handling is wired

    assert booking_id is not None