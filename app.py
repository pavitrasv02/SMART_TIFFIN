"""
Annapoorna Tiffin Centre – Smart Lunch Order Management System
Flask application entry-point.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone, timedelta, date as date_type
from flask import Flask, render_template, request, jsonify, redirect, url_for

import config
import database

# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------

def create_app(db_path: str | None = None) -> Flask:
    app = Flask(__name__)
    app.config["DATABASE_PATH"] = db_path or config.DATABASE_PATH

    # Initialise DB (creates table + seeds data) on first run
    database.init_db(app.config["DATABASE_PATH"])

    # -----------------------------------------------------------------
    # Helpers
    # -----------------------------------------------------------------

    def _ist_now() -> datetime:
        """Return the current datetime in IST (UTC+5:30)."""
        ist_offset = timedelta(hours=5, minutes=30)
        return datetime.now(timezone.utc).astimezone(timezone(ist_offset))

    # Deterministic-ish realistic daily totals for past weekdays.
    # Seeded per ISO-date string so the same day always shows the same number.
    _REALISTIC_BOXES = [220, 228, 234, 241, 237, 245, 230, 226, 243, 238, 251, 222]

    def _weekly_calendar(today: date_type, today_boxes: int) -> list[dict]:
        """
        Return a list of 7 dicts representing Mon–Sun of the current IST week.
        Each dict has: iso_date, day_short ('Mon'), day_num (int),
                       is_today (bool), is_past (bool), boxes (int|None).
        """
        # Monday of the current week
        monday = today - timedelta(days=today.weekday())
        cal = []
        for i in range(7):
            d = monday + timedelta(days=i)
            is_today = (d == today)
            is_past  = (d < today)
            if is_today:
                boxes = today_boxes
            elif is_past:
                # Pick a stable realistic number from the seed list
                seed_idx = int(d.strftime("%j")) % len(_REALISTIC_BOXES)
                boxes = _REALISTIC_BOXES[seed_idx]
            else:
                boxes = None          # future day → show "—"
            cal.append({
                "iso_date":  d.isoformat(),
                "day_short": d.strftime("%a"),   # Mon, Tue …
                "day_num":   d.day,
                "is_today":  is_today,
                "is_past":   is_past,
                "boxes":     boxes,
            })
        return cal

    def _evaluate_order(hour: int, minute: int) -> str:
        """Return 'Accepted' or 'Rejected' based on the cutoff rule."""
        if (hour, minute) < (config.CUTOFF_HOUR, config.CUTOFF_MINUTE):
            return "Accepted"
        return "Rejected"

    def _validate_order(data: dict) -> str | None:
        """
        Validate the incoming order payload.
        Returns an error message string on failure, or None if valid.
        """
        office_name = (data.get("office_name") or "").strip()
        if not office_name:
            return "Office name cannot be empty."

        kitchen = data.get("kitchen", "")
        if kitchen not in config.KITCHEN_CHOICES:
            return f"Kitchen must be one of: {', '.join(config.KITCHEN_CHOICES)}."

        try:
            veg_qty = int(data.get("veg_qty", 0))
            non_veg_qty = int(data.get("non_veg_qty", 0))
        except (ValueError, TypeError):
            return "Quantities must be whole numbers."

        if veg_qty < 0 or non_veg_qty < 0:
            return "Quantities cannot be negative."

        if veg_qty + non_veg_qty == 0:
            return "Order must include at least one box (veg or non-veg)."

        return None

    # -----------------------------------------------------------------
    # Routes
    # -----------------------------------------------------------------

    @app.route("/")
    def index():
        now        = _ist_now()
        today      = now.date()
        db_path    = app.config["DATABASE_PATH"]
        stats      = database.fetch_dashboard_stats(today.isoformat(), db_path)
        today_boxes = stats["total_boxes"]
        weekly_cal  = _weekly_calendar(today, today_boxes)

        return render_template("index.html",
                               app_name=config.APP_NAME,
                               app_location=config.APP_LOCATION,
                               cutoff_hour=config.CUTOFF_HOUR,
                               cutoff_minute=config.CUTOFF_MINUTE,
                               weekly_calendar=weekly_cal)

    # ------------------------------------------------------------------
    # POST: reset demo data
    # ------------------------------------------------------------------
    @app.route("/reset-demo", methods=["POST"])
    def reset_demo():
        """Clear all orders and re-seed the 4 canonical sample orders."""
        db_path = app.config["DATABASE_PATH"]
        database.reset_to_seed_data(db_path)
        return redirect(url_for("index") + "#dashboard")

    # ------------------------------------------------------------------
    # POST: reset to zero (wipe all orders, no re-seed)
    # ------------------------------------------------------------------
    @app.route("/reset-zero", methods=["POST"])
    def reset_zero():
        """Delete all orders so every KPI reads 0."""
        db_path = app.config["DATABASE_PATH"]
        database.clear_all_orders(db_path)
        return redirect(url_for("index") + "#dashboard")

    # ------------------------------------------------------------------
    # API: current IST time
    # ------------------------------------------------------------------
    @app.route("/api/time")
    def api_time():
        now = _ist_now()
        return jsonify({
            "iso": now.isoformat(),
            "display": now.strftime("%I:%M:%S %p IST"),
            "date": now.date().isoformat(),
            "hour": now.hour,
            "minute": now.minute,
        })

    # ------------------------------------------------------------------
    # API: submit an order
    # ------------------------------------------------------------------
    @app.route("/api/order", methods=["POST"])
    def api_order():
        data = request.get_json(force=True, silent=True) or {}

        # 1. Validate inputs
        error = _validate_order(data)
        if error:
            return jsonify({"success": False, "message": error}), 400

        office_name = data["office_name"].strip()
        kitchen     = data["kitchen"]
        veg_qty     = int(data.get("veg_qty", 0))
        non_veg_qty = int(data.get("non_veg_qty", 0))

        # 2. Determine order time
        # If a simulated time is provided (for demo), use it; otherwise use real IST.
        sim_hour   = data.get("sim_hour")
        sim_minute = data.get("sim_minute")
        db_path    = app.config["DATABASE_PATH"]

        if sim_hour is not None and sim_minute is not None:
            try:
                hour   = int(sim_hour)
                minute = int(sim_minute)
                if not (0 <= hour <= 23 and 0 <= minute <= 59):
                    raise ValueError
            except (ValueError, TypeError):
                return jsonify({"success": False,
                                "message": "Invalid simulated time."}), 400
            order_date = _ist_now().date().isoformat()
        else:
            now        = _ist_now()
            hour       = now.hour
            minute     = now.minute
            order_date = now.date().isoformat()

        order_time = f"{hour:02d}:{minute:02d}"

        # 3. Apply business rule
        status = _evaluate_order(hour, minute)

        # 4. Persist
        new_id = database.insert_order(
            office_name=office_name,
            kitchen=kitchen,
            veg_qty=veg_qty,
            non_veg_qty=non_veg_qty,
            status=status,
            order_date=order_date,
            order_time=order_time,
            db_path=db_path,
        )

        # 5. Build human-readable display time (12-h)
        dt_disp = datetime(2000, 1, 1, hour, minute)
        display_time = dt_disp.strftime("%I:%M %p IST")

        message = (
            f"Order accepted for {office_name} ({kitchen}) at {display_time}."
            if status == "Accepted"
            else f"Order rejected – received at {display_time}, after the 10:00 AM cutoff."
        )

        return jsonify({
            "success": True,
            "id": new_id,
            "status": status,
            "message": message,
            "order_time": display_time,
        }), 201

    # ------------------------------------------------------------------
    # API: dashboard data
    # ------------------------------------------------------------------
    @app.route("/api/dashboard")
    def api_dashboard():
        # Allow an optional ?date= param (ISO format) for testing; default is today IST
        date_param = request.args.get("date")
        if date_param:
            order_date = date_param
        else:
            order_date = _ist_now().date().isoformat()

        db_path = app.config["DATABASE_PATH"]
        stats   = database.fetch_dashboard_stats(order_date, db_path)
        orders  = database.fetch_today_orders(order_date, db_path)

        order_list = [
            {
                "id":           row["id"],
                "office_name":  row["office_name"],
                "kitchen":      row["kitchen"],
                "veg_qty":      row["veg_qty"],
                "non_veg_qty":  row["non_veg_qty"],
                "status":       row["status"],
                "order_time":   _fmt_time(row["order_time"]),
            }
            for row in orders
        ]

        return jsonify({
            "stats":  stats,
            "orders": order_list,
            "date":   order_date,
        })

    # ------------------------------------------------------------------
    # Helper: format HH:MM -> 12-h display
    # ------------------------------------------------------------------
    def _fmt_time(hhmm: str) -> str:
        try:
            h, m = map(int, hhmm.split(":"))
            return datetime(2000, 1, 1, h, m).strftime("%I:%M %p")
        except Exception:
            return hhmm

    return app


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
