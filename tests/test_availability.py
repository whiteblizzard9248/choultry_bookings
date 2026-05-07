import pytest


@pytest.mark.asyncio
async def test_day_availability(client):

    res = await client.get(
        "/availability?hall_id=1&date=2026-05-10"
    )

    assert res.status_code == 200
    data = res.json()

    assert "slots" in data


@pytest.mark.asyncio
async def test_range_availability(client):

    res = await client.get(
        "/availability/range?hall_id=1&start=2026-05-01&end=2026-05-05"
    )

    assert res.status_code == 200
    data = res.json()

    assert len(data["days"]) == 5