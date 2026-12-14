"""
Central configuration for Annapoorna Tiffin Centre – Smart Lunch Order Management System.
All business-rule constants live here so changes propagate everywhere.
"""

import os

# ---------------------------------------------------------------------------
# Cutoff time (Asia/Kolkata / IST)
# Orders submitted BEFORE this time are ACCEPTED.
# Orders submitted AT or AFTER this time are REJECTED.
# ---------------------------------------------------------------------------
CUTOFF_HOUR: int = 11
CUTOFF_MINUTE: int = 30

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
DATABASE_PATH: str = os.environ.get("DATABASE_PATH", "orders.db")

# ---------------------------------------------------------------------------
# Kitchen labels
# ---------------------------------------------------------------------------
KITCHEN_CHOICES: list[str] = ["Kitchen 1", "Kitchen 2"]

# ---------------------------------------------------------------------------
# Timezone
# ---------------------------------------------------------------------------
TIMEZONE: str = "Asia/Kolkata"

# ---------------------------------------------------------------------------
# Application metadata
# ---------------------------------------------------------------------------
APP_NAME: str = "Annapoorna Tiffin Centre"
APP_LOCATION: str = "Mysuru"
