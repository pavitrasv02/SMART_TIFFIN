"""
Automated test suite for Annapoorna Tiffin Centre – Smart Lunch Order Management System.
Run with:  pytest -v
"""

import json
import os
import tempfile
import pytest

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def client(tmp_path):
    """
    Create a fresh Flask test client backed by a temporary SQLite database.
    Each test gets an isolated, pre-seeded DB so tests are independent.
    """
    db_path = str(tmp_path / "test_orders.db")

    # Set the env var so config.py picks up the temp path (belt-and-suspenders)
    os.environ["DATABASE_PATH"] = db_path

    # Import *after* setting env so create_app uses tmp db
    from app import create_app

    flask_app = create_app(db_path=db_path)
    flask_app.config["TESTING"] = True

    with flask_app.test_client() as c:
        yield c

    # Teardown: unset env var
    os.environ.pop("DATABASE_PATH", None)


# ---------------------------------------------------------------------------
# Helper: post an order with a simulated time
# ---------------------------------------------------------------------------

def post_order(client, office, kitchen, veg, non_veg, hour, minute):
    payload = {
        "office_name": office,
        "kitchen":     kitchen,
        "veg_qty":     veg,
        "non_veg_qty": non_veg,
        "sim_hour":    hour,
        "sim_minute":  minute,
    }
    return client.post(
        "/api/order",
        data=json.dumps(payload),
        content_type="application/json",
    )


# ---------------------------------------------------------------------------
# 1. Order before 10:00 AM is ACCEPTED
# ---------------------------------------------------------------------------

class TestCutoffAcceptance:

    def test_order_at_0958_is_accepted(self, client):
        """An order at 09:58 AM must be accepted."""
        res  = post_order(client, "Morning Office", "Kitchen 1", 10, 5, 9, 58)
        data = res.get_json()

        assert res.status_code == 201
        assert data["success"] is True
        assert data["status"]  == "Accepted"

    def test_order_at_0100_is_accepted(self, client):
        """An order at 01:00 AM (very early) must be accepted."""
        res  = post_order(client, "Early Bird Office", "Kitchen 2", 5, 0, 1, 0)
        data = res.get_json()

        assert res.status_code == 201
        assert data["status"]  == "Accepted"

    def test_order_at_0959_is_accepted(self, client):
        """The last-minute 09:59 AM order must still be accepted."""
        res  = post_order(client, "Last Minute Inc", "Kitchen 1", 1, 0, 9, 59)
        data = res.get_json()

        assert res.status_code == 201
        assert data["status"]  == "Accepted"


# ---------------------------------------------------------------------------
# 2. Order AT exactly 10:00 AM is REJECTED
# ---------------------------------------------------------------------------

class TestCutoffRejectionExact:

    def test_order_at_1000_is_rejected(self, client):
        """An order placed at exactly 10:00 AM must be rejected."""
        res  = post_order(client, "On-Time Office", "Kitchen 1", 10, 0, 10, 0)
        data = res.get_json()

        assert res.status_code == 201
        assert data["success"] is True
        assert data["status"]  == "Rejected"

    def test_message_mentions_cutoff_on_exact_rejection(self, client):
        """Rejection message must reference the cutoff time."""
        res  = post_order(client, "On-Time Office", "Kitchen 2", 0, 5, 10, 0)
        data = res.get_json()

        assert "10:00" in data["message"] or "cutoff" in data["message"].lower()


# ---------------------------------------------------------------------------
# 3. Order AFTER 10:00 AM is REJECTED
# ---------------------------------------------------------------------------

class TestCutoffRejectionLate:

    def test_order_at_1004_is_rejected(self, client):
        """An order at 10:04 AM must be rejected."""
        res  = post_order(client, "Late Office", "Kitchen 2", 0, 10, 10, 4)
        data = res.get_json()

        assert res.status_code == 201
        assert data["status"]  == "Rejected"

    def test_order_at_1200_is_rejected(self, client):
        """An order at noon must be rejected."""
        res  = post_order(client, "Lunch Late Office", "Kitchen 1", 5, 5, 12, 0)
        data = res.get_json()

        assert res.status_code == 201
        assert data["status"]  == "Rejected"

    def test_order_at_2359_is_rejected(self, client):
        """An order at 11:59 PM must be rejected."""
        res  = post_order(client, "Night Owl Corp", "Kitchen 2", 1, 0, 23, 59)
        data = res.get_json()

        assert res.status_code == 201
        assert data["status"]  == "Rejected"


# ---------------------------------------------------------------------------
# 4. Kitchen-wise totals calculate accurately
# ---------------------------------------------------------------------------

class TestKitchenTotals:

    def test_kitchen_totals_match_seed_data(self, client):
        """
        Seed data:
          Kitchen 1 (accepted): 40v+20n (Hebbal) + 15v+0n (Saraswathipuram) = 55v / 20n = 75 boxes
          Kitchen 2 (accepted): 30v+0n  (Hospital)                           = 30v /  0n = 30 boxes
          Law College (Kitchen 2, 10:04) is REJECTED and must NOT appear in totals.
        """
        res  = client.get("/api/dashboard")
        data = res.get_json()

        assert res.status_code == 200

        k = data["stats"]["kitchens"]

        k1 = k.get("Kitchen 1", {})
        assert k1.get("veg")     == 55, f"K1 veg should be 55, got {k1.get('veg')}"
        assert k1.get("non_veg") == 20, f"K1 non-veg should be 20, got {k1.get('non_veg')}"

        k2 = k.get("Kitchen 2", {})
        assert k2.get("veg")     == 30, f"K2 veg should be 30, got {k2.get('veg')}"
        assert k2.get("non_veg") ==  0, f"K2 non-veg should be 0, got {k2.get('non_veg')}"

    def test_grand_totals_match_seed_data(self, client):
        """Grand totals: 85 Veg + 20 Non-Veg = 105 boxes (accepted only)."""
        res  = client.get("/api/dashboard")
        data = res.get_json()

        stats = data["stats"]
        assert stats["total_veg"]     == 85,  f"Total veg should be 85, got {stats['total_veg']}"
        assert stats["total_non_veg"] == 20,  f"Total non-veg should be 20, got {stats['total_non_veg']}"
        assert stats["total_boxes"]   == 105, f"Total boxes should be 105, got {stats['total_boxes']}"


# ---------------------------------------------------------------------------
# 5. Rejected orders are excluded from ALL totals
# ---------------------------------------------------------------------------

class TestRejectedExclusion:

    def test_rejected_orders_excluded_from_kitchen_totals(self, client):
        """
        Add a late order then verify totals don't change.
        """
        res_before = client.get("/api/dashboard").get_json()
        before_total = res_before["stats"]["total_boxes"]

        # This order is AFTER cutoff – should NOT add to totals
        post_order(client, "Late Extra Office", "Kitchen 1", 100, 50, 11, 30)

        res_after = client.get("/api/dashboard").get_json()
        after_total = res_after["stats"]["total_boxes"]

        assert after_total == before_total, (
            f"Late order should not change totals: {before_total} → {after_total}"
        )

    def test_rejected_count_increments_correctly(self, client):
        """Rejected count must increment; accepted count must stay unchanged."""
        base = client.get("/api/dashboard").get_json()["stats"]
        base_accepted = base["accepted_count"]
        base_rejected = base["rejected_count"]

        # Submit one more late order
        post_order(client, "Another Late Corp", "Kitchen 2", 0, 5, 10, 15)

        after = client.get("/api/dashboard").get_json()["stats"]
        assert after["accepted_count"] == base_accepted
        assert after["rejected_count"] == base_rejected + 1

    def test_accepted_order_increments_total(self, client):
        """An accepted order must increase the total_boxes count correctly."""
        base = client.get("/api/dashboard").get_json()["stats"]

        post_order(client, "New Morning Office", "Kitchen 1", 8, 2, 8, 30)

        after = client.get("/api/dashboard").get_json()["stats"]
        assert after["total_boxes"]   == base["total_boxes"]   + 10
        assert after["total_veg"]     == base["total_veg"]     + 8
        assert after["total_non_veg"] == base["total_non_veg"] + 2


# ---------------------------------------------------------------------------
# 6. Invalid inputs are properly rejected
# ---------------------------------------------------------------------------

class TestInputValidation:

    def test_empty_office_name_rejected(self, client):
        """An empty office name must return HTTP 400."""
        payload = {"office_name": "", "kitchen": "Kitchen 1",
                   "veg_qty": 10, "non_veg_qty": 0}
        res  = client.post("/api/order", data=json.dumps(payload),
                           content_type="application/json")
        data = res.get_json()

        assert res.status_code == 400
        assert data["success"] is False
        assert "empty" in data["message"].lower() or "name" in data["message"].lower()

    def test_whitespace_only_office_name_rejected(self, client):
        """A whitespace-only office name must be treated as empty."""
        payload = {"office_name": "   ", "kitchen": "Kitchen 1",
                   "veg_qty": 5, "non_veg_qty": 0}
        res  = client.post("/api/order", data=json.dumps(payload),
                           content_type="application/json")
        assert res.status_code == 400

    def test_negative_veg_qty_rejected(self, client):
        """Negative veg quantity must return HTTP 400."""
        payload = {"office_name": "Test Office", "kitchen": "Kitchen 1",
                   "veg_qty": -5, "non_veg_qty": 0}
        res  = client.post("/api/order", data=json.dumps(payload),
                           content_type="application/json")
        data = res.get_json()

        assert res.status_code == 400
        assert data["success"] is False

    def test_negative_non_veg_qty_rejected(self, client):
        """Negative non-veg quantity must return HTTP 400."""
        payload = {"office_name": "Test Office", "kitchen": "Kitchen 2",
                   "veg_qty": 0, "non_veg_qty": -3}
        res  = client.post("/api/order", data=json.dumps(payload),
                           content_type="application/json")
        assert res.status_code == 400

    def test_zero_total_boxes_rejected(self, client):
        """Zero total (veg=0, non_veg=0) must return HTTP 400."""
        payload = {"office_name": "Zero Office", "kitchen": "Kitchen 1",
                   "veg_qty": 0, "non_veg_qty": 0}
        res  = client.post("/api/order", data=json.dumps(payload),
                           content_type="application/json")
        data = res.get_json()

        assert res.status_code == 400
        assert data["success"] is False
        assert "one box" in data["message"].lower() or "zero" in data["message"].lower() or "0" in data["message"]

    def test_invalid_kitchen_rejected(self, client):
        """An unrecognised kitchen name must return HTTP 400."""
        payload = {"office_name": "Test Office", "kitchen": "Kitchen 99",
                   "veg_qty": 5, "non_veg_qty": 0}
        res  = client.post("/api/order", data=json.dumps(payload),
                           content_type="application/json")
        assert res.status_code == 400

    def test_valid_order_returns_201(self, client):
        """A valid order must return HTTP 201 with success=True."""
        payload = {"office_name": "Valid Office", "kitchen": "Kitchen 1",
                   "veg_qty": 5, "non_veg_qty": 2,
                   "sim_hour": 9, "sim_minute": 0}
        res  = client.post("/api/order", data=json.dumps(payload),
                           content_type="application/json")
        data = res.get_json()

        assert res.status_code == 201
        assert data["success"] is True
        assert "id" in data


# ---------------------------------------------------------------------------
# 7. API – /api/time
# ---------------------------------------------------------------------------

class TestTimeAPI:

    def test_time_endpoint_returns_expected_fields(self, client):
        res  = client.get("/api/time")
        data = res.get_json()

        assert res.status_code == 200
        for field in ("iso", "display", "date", "hour", "minute"):
            assert field in data, f"Missing field: {field}"

    def test_time_hour_in_valid_range(self, client):
        data = client.get("/api/time").get_json()
        assert 0 <= data["hour"] <= 23
        assert 0 <= data["minute"] <= 59


# ---------------------------------------------------------------------------
# 8. Dashboard API
# ---------------------------------------------------------------------------

class TestDashboardAPI:

    def test_dashboard_returns_expected_keys(self, client):
        res  = client.get("/api/dashboard")
        data = res.get_json()

        assert res.status_code == 200
        assert "stats"  in data
        assert "orders" in data
        assert "date"   in data

    def test_stats_contains_required_keys(self, client):
        stats = client.get("/api/dashboard").get_json()["stats"]
        for key in ("total_boxes", "total_veg", "total_non_veg",
                    "accepted_count", "rejected_count", "kitchens"):
            assert key in stats, f"Missing stats key: {key}"

    def test_seed_accepted_count_is_three(self, client):
        """3 of the 4 seed orders are accepted."""
        stats = client.get("/api/dashboard").get_json()["stats"]
        assert stats["accepted_count"] == 3

    def test_seed_rejected_count_is_one(self, client):
        """1 of the 4 seed orders is rejected (Law College, 10:04)."""
        stats = client.get("/api/dashboard").get_json()["stats"]
        assert stats["rejected_count"] == 1
