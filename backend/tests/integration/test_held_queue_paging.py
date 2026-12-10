"""An unpaid bill remains discoverable when an earlier page changes during checkout."""
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.models import Order, Shift


@pytest.mark.asyncio
@pytest.mark.integration
async def test_held_queue_ties_and_settled_cursor_row(client, session, seed_owner):
    company, branch, terminal, owner = (seed_owner[key] for key in ("company", "branch", "terminal", "owner"))
    now = datetime.now(UTC)
    shift = Shift(id=uuid4(), company_id=company.id, branch_id=branch.id, terminal_id=terminal.id,
                  opened_by=owner.id, opened_at=now, opening_float_minor=0, expected_minor=0, status="open")
    session.add(shift)
    await session.flush()
    orders = [
        Order(id=uuid4(), company_id=company.id, branch_id=branch.id, terminal_id=terminal.id,
              shift_id=shift.id, opened_by=owner.id, type="takeaway", status="held", opened_at=now,
              created_at=now, held_at=now, subtotal_minor=500, total_minor=500)
        for _ in range(3)
    ]
    session.add_all(orders)
    await session.commit()
    login = await client.post("/api/v1/auth/login", json={"email": owner.email, "password": seed_owner["password"]})
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}", "X-Terminal-Id": str(terminal.id)}
    path = "/api/v1/pos/orders"
    query = {"status": "held", "limit": 1}
    page = await client.get(path, headers=headers, params=query)
    assert page.status_code == 200, page.text
    ordered = sorted(orders, key=lambda order: order.id)
    assert [row["id"] for row in page.json()] == [str(ordered[0].id)]
    assert page.headers["X-Held-Orders-Page"] == "1"
    cursor = page.headers["X-Next-Held-Order-Cursor"]
    # Simulate a bill leaving the queue while the cashier is fetching page two.
    ordered[0].status = "void"
    await session.commit()
    page = await client.get(path, headers=headers, params={**query, "limit": 2, "held_cursor": cursor})
    assert page.status_code == 200, page.text
    assert [row["id"] for row in page.json()] == [str(order.id) for order in ordered[1:]]
    assert "X-Next-Held-Order-Cursor" not in page.headers
    for extra in ({"status": "paid"}, {"table_id": str(uuid4())}, {"held_cursor": "broken"}):
        rejected = await client.get(path, headers=headers, params={**query, "held_cursor": cursor, **extra})
        assert rejected.status_code == 422
