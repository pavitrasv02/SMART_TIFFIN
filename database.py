"""
Database initialisation and seed-data helpers for Annapoorna Tiffin Centre.

Uses only the standard-library sqlite3 module – no ORM required.
"""

import sqlite3
from datetime import date
from config import DATABASE_PATH


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS orders (
    id          INTEGER  PRIMARY KEY AUTOINCREMENT,
    office_name TEXT     NOT NULL,
    kitchen     TEXT     NOT NULL,
    veg_qty     INTEGER  NOT NULL DEFAULT 0,
    non_veg_qty INTEGER  NOT NULL DEFAULT 0,
    status      TEXT     NOT NULL,          -- 'Accepted' | 'Rejected'
    order_date  TEXT     NOT NULL,          -- ISO date  YYYY-MM-DD
    order_time  TEXT     NOT NULL           -- HH:MM  (24-h, IST)
);
"""

# ---------------------------------------------------------------------------
# Seed data – exactly the 4 sample orders specified in the brief.
# Times stored in 24-h format; dates default to today so the dashboard
# always shows them without date-filtering complications.
# ---------------------------------------------------------------------------

SEED_ORDERS = [
    # (office_name, kitchen, veg_qty, non_veg_qty, status, order_time)
    ("Hebbal Software Office",       "Kitchen 1", 40, 20, "Accepted", "09:12"),
    ("Saraswathipuram Bank Branch",  "Kitchen 1", 15,  0, "Accepted", "09:58"),
    ("Law College Office",           "Kitchen 2",  0, 10, "Rejected", "10:04"),
    ("Hospital Admin",               "Kitchen 2", 30,  0, "Accepted", "08:40"),
]


# ---------------------------------------------------------------------------
# Public helpers
# ---------------------------------------------------------------------------

def get_connection(db_path: str = DATABASE_PATH) -> sqlite3.Connection:
    """Return a sqlite3 connection with row_factory set to Row."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = DATABASE_PATH) -> None:
    """Create the orders table and insert seed rows if the table is empty."""
    conn = get_connection(db_path)
    try:
        with conn:
            conn.execute(CREATE_TABLE_SQL)
            row_count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
            if row_count == 0:
                today = date.today().isoformat()
                conn.executemany(
                    """
                    INSERT INTO orders
                        (office_name, kitchen, veg_qty, non_veg_qty,
                         status, order_date, order_time)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (o[0], o[1], o[2], o[3], o[4], today, o[5])
                        for o in SEED_ORDERS
                    ],
                )
    finally:
        conn.close()


def insert_order(
    office_name: str,
    kitchen: str,
    veg_qty: int,
    non_veg_qty: int,
    status: str,
    order_date: str,
    order_time: str,
    db_path: str = DATABASE_PATH,
) -> int:
    """Insert a new order and return the new row id."""
    conn = get_connection(db_path)
    try:
        with conn:
            cur = conn.execute(
                """
                INSERT INTO orders
                    (office_name, kitchen, veg_qty, non_veg_qty,
                     status, order_date, order_time)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (office_name, kitchen, veg_qty, non_veg_qty,
                 status, order_date, order_time),
            )
            return cur.lastrowid
    finally:
        conn.close()


def fetch_today_orders(
    order_date: str,
    db_path: str = DATABASE_PATH,
) -> list[sqlite3.Row]:
    """Return all orders for the given ISO date, newest first."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT * FROM orders
            WHERE order_date = ?
            ORDER BY order_time DESC
            """,
            (order_date,),
        ).fetchall()
        return rows
    finally:
        conn.close()


def clear_all_orders(db_path: str = DATABASE_PATH) -> None:
    """
    Delete every row from the orders table and reset the autoincrement counter.
    Used by the /reset-zero route so the dashboard shows all-zero KPIs.
    """
    conn = get_connection(db_path)
    try:
        with conn:
            conn.execute("DELETE FROM orders")
            conn.execute("DELETE FROM sqlite_sequence WHERE name = 'orders'")
    finally:
        conn.close()


def reset_to_seed_data(db_path: str = DATABASE_PATH) -> None:
    """
    Delete ALL orders from the table and re-insert the 4 canonical seed rows.
    Used by the /reset-demo route so presentations always start clean.
    """
    conn = get_connection(db_path)
    try:
        with conn:
            conn.execute("DELETE FROM orders")
            # Reset the autoincrement counter so IDs start from 1 again
            conn.execute(
                "DELETE FROM sqlite_sequence WHERE name = 'orders'"
            )
            today = date.today().isoformat()
            conn.executemany(
                """
                INSERT INTO orders
                    (office_name, kitchen, veg_qty, non_veg_qty,
                     status, order_date, order_time)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (o[0], o[1], o[2], o[3], o[4], today, o[5])
                    for o in SEED_ORDERS
                ],
            )
    finally:
        conn.close()


def fetch_dashboard_stats(
    order_date: str,
    db_path: str = DATABASE_PATH,
) -> dict:
    """
    Return aggregated KPIs for the given date.

    Only ACCEPTED orders count toward box totals.
    """
    conn = get_connection(db_path)
    try:
        # Grand totals (accepted only)
        grand = conn.execute(
            """
            SELECT
                COALESCE(SUM(veg_qty), 0)     AS total_veg,
                COALESCE(SUM(non_veg_qty), 0) AS total_non_veg,
                COUNT(*)                       AS accepted_count
            FROM orders
            WHERE order_date = ? AND status = 'Accepted'
            """,
            (order_date,),
        ).fetchone()

        rejected_count = conn.execute(
            "SELECT COUNT(*) FROM orders WHERE order_date = ? AND status = 'Rejected'",
            (order_date,),
        ).fetchone()[0]

        # Per-kitchen breakdown (accepted only)
        kitchen_rows = conn.execute(
            """
            SELECT
                kitchen,
                COALESCE(SUM(veg_qty), 0)     AS veg,
                COALESCE(SUM(non_veg_qty), 0) AS non_veg,
                COUNT(*)                       AS count
            FROM orders
            WHERE order_date = ? AND status = 'Accepted'
            GROUP BY kitchen
            """,
            (order_date,),
        ).fetchall()

        kitchens: dict = {}
        for row in kitchen_rows:
            kitchens[row["kitchen"]] = {
                "veg": row["veg"],
                "non_veg": row["non_veg"],
                "count": row["count"],
            }

        total_veg = grand["total_veg"]
        total_non_veg = grand["total_non_veg"]

        return {
            "total_boxes": total_veg + total_non_veg,
            "total_veg": total_veg,
            "total_non_veg": total_non_veg,
            "accepted_count": grand["accepted_count"],
            "rejected_count": rejected_count,
            "kitchens": kitchens,
        }
    finally:
        conn.close()
