"""Database access layer for Smart Farm Market."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from typing import Iterator

import pandas as pd
import streamlit as st

DB_PATH = os.getenv("SMART_FARM_DB_PATH", "smart_farm.db")


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Yield a configured SQLite connection and always close it cleanly."""
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    try:
        yield conn
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _column_names(conn: sqlite3.Connection, table: str) -> set[str]:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {row["name"] for row in rows}


def init_db() -> None:
    """Create tables and run safe, idempotent schema migrations."""
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS farmers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT UNIQUE NOT NULL,
                email TEXT,
                village TEXT NOT NULL,
                password_hash TEXT,
                account_status TEXT NOT NULL DEFAULT 'Approved',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS buyers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS crops (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_id INTEGER NOT NULL,
                crop_name TEXT NOT NULL,
                quantity REAL NOT NULL,
                unit TEXT NOT NULL,
                location TEXT NOT NULL,
                expected_price REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'Available',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (farmer_id) REFERENCES farmers(id)
            );

            CREATE TABLE IF NOT EXISTS purchase_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                crop_id INTEGER NOT NULL,
                buyer_id INTEGER,
                buyer_name TEXT NOT NULL,
                buyer_phone TEXT NOT NULL,
                requested_quantity REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (crop_id) REFERENCES crops(id),
                FOREIGN KEY (buyer_id) REFERENCES buyers(id)
            );

            CREATE TABLE IF NOT EXISTS price_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                crop_name TEXT NOT NULL,
                unit TEXT NOT NULL,
                target_price REAL NOT NULL,
                condition TEXT NOT NULL,
                owner_role TEXT,
                owner_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS farmer_notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_id INTEGER NOT NULL,
                purchase_request_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                is_read INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (farmer_id) REFERENCES farmers(id),
                FOREIGN KEY (purchase_request_id) REFERENCES purchase_requests(id)
            );
            """
        )

        # Migrations for older databases created before new columns existed.
        farmer_cols = _column_names(conn, "farmers")
        if "password_hash" not in farmer_cols:
            conn.execute("ALTER TABLE farmers ADD COLUMN password_hash TEXT")
        if "account_status" not in farmer_cols:
            conn.execute(
                "ALTER TABLE farmers ADD COLUMN account_status TEXT NOT NULL DEFAULT 'Approved'"
            )
        if "email" not in farmer_cols:
            conn.execute("ALTER TABLE farmers ADD COLUMN email TEXT")

        conn.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_farmers_email_unique
            ON farmers (LOWER(email))
            WHERE email IS NOT NULL AND TRIM(email) != ''
            """
        )

        req_cols = _column_names(conn, "purchase_requests")
        if "buyer_id" not in req_cols:
            conn.execute(
                "ALTER TABLE purchase_requests ADD COLUMN buyer_id INTEGER REFERENCES buyers(id)"
            )

        alert_cols = _column_names(conn, "price_alerts")
        if "owner_role" not in alert_cols:
            conn.execute("ALTER TABLE price_alerts ADD COLUMN owner_role TEXT")
        if "owner_id" not in alert_cols:
            conn.execute("ALTER TABLE price_alerts ADD COLUMN owner_id INTEGER")

        conn.commit()


def seed_demo_data() -> None:
    """Seed initial demo farmers and crop listings if they are absent."""
    demo_farmers = [
        ("Suresh", "0000000011", "Guntakal"),
        ("Venkat", "0000000012", "Uravakonda"),
        ("Padma", "0000000013", "Rayadurg"),
        ("Ravi", "0000000014", "Hindupur"),
        ("Sarala", "0000000015", "Dharmavaram"),
        ("Mohan", "0000000016", "Penukonda"),
        ("Anitha", "0000000017", "Kadiri"),
        ("Raghu", "0000000018", "Puttaparthi"),
        ("Shankar", "0000000019", "Gooty"),
        ("Geetha", "0000000020", "Singanamala"),
    ]

    demo_crops = [
        ("0000000011", "Tomato", 600, "Kg", "Guntakal", 20),
        ("0000000011", "Onion", 400, "Kg", "Guntakal", 25),
        ("0000000012", "Groundnut", 800, "Kg", "Uravakonda", 65),
        ("0000000012", "Bengal Gram", 300, "Kg", "Uravakonda", 72),
        ("0000000013", "Rice", 1000, "Kg", "Rayadurg", 35),
        ("0000000013", "Chilli", 250, "Kg", "Rayadurg", 90),
        ("0000000014", "Maize", 700, "Kg", "Hindupur", 28),
        ("0000000014", "Tomato", 500, "Kg", "Hindupur", 18),
        ("0000000015", "Sunflower", 450, "Kg", "Dharmavaram", 55),
        ("0000000015", "Groundnut", 600, "Kg", "Dharmavaram", 63),
        ("0000000016", "Millets", 350, "Kg", "Penukonda", 45),
        ("0000000016", "Rice", 900, "Kg", "Penukonda", 34),
        ("0000000017", "Onion", 550, "Kg", "Kadiri", 24),
        ("0000000017", "Chilli", 200, "Kg", "Kadiri", 95),
        ("0000000018", "Maize", 650, "Kg", "Puttaparthi", 27),
        ("0000000018", "Groundnut", 500, "Kg", "Puttaparthi", 62),
        ("0000000019", "Tomato", 750, "Kg", "Gooty", 19),
        ("0000000019", "Bengal Gram", 400, "Kg", "Gooty", 70),
        ("0000000020", "Rice", 850, "Kg", "Singanamala", 33),
        ("0000000020", "Sunflower", 300, "Kg", "Singanamala", 56),
    ]

    with get_connection() as conn:
        conn.executemany(
            """
            INSERT OR IGNORE INTO farmers (name, phone, village, account_status)
            VALUES (?, ?, ?, 'Approved')
            """,
            demo_farmers,
        )

        for phone, crop_name, quantity, unit, location, price in demo_crops:
            farmer = conn.execute(
                "SELECT id FROM farmers WHERE phone = ?", (phone,)
            ).fetchone()
            if not farmer:
                continue
            exists = conn.execute(
                "SELECT id FROM crops WHERE farmer_id = ? AND crop_name = ?",
                (farmer["id"], crop_name),
            ).fetchone()
            if not exists:
                conn.execute(
                    """
                    INSERT INTO crops
                        (farmer_id, crop_name, quantity, unit, location, expected_price, status)
                    VALUES (?, ?, ?, ?, ?, ?, 'Available')
                    """,
                    (farmer["id"], crop_name, quantity, unit, location, price),
                )

        conn.commit()


@st.cache_resource
def ensure_initialized() -> bool:
    """Initialize database schema and demo records once per server process."""
    init_db()
    seed_demo_data()
    return True


def get_available_crops_df() -> pd.DataFrame:
    """Return available crop listings along with reserved and remaining stock."""
    query = """
        SELECT
            c.id AS listing_id,
            c.farmer_id,
            c.crop_name,
            c.quantity,
            c.unit,
            c.location,
            c.expected_price,
            c.status,
            c.created_at,
            f.name AS farmer_name,
            f.village AS village,
            COALESCE(
                (
                    SELECT SUM(pr.requested_quantity)
                    FROM purchase_requests pr
                    WHERE pr.crop_id = c.id
                      AND pr.status IN ('Pending', 'Accepted', 'Completed')
                ),
                0
            ) AS reserved_qty
        FROM crops c
        JOIN farmers f ON c.farmer_id = f.id
        WHERE c.status = 'Available'
        ORDER BY c.id DESC
    """
    with get_connection() as conn:
        df = pd.read_sql_query(query, conn)
    if not df.empty:
        df["remaining_qty"] = (df["quantity"] - df["reserved_qty"]).clip(lower=0.0)
    else:
        df["remaining_qty"] = pd.Series(dtype="float64")
    return df


def get_farmer_crops_df(farmer_id: int) -> pd.DataFrame:
    """Return all crop listings owned by a farmer, including status and remaining stock."""
    query = """
        SELECT
            c.id AS listing_id,
            f.name AS farmer_name,
            c.crop_name,
            c.quantity,
            c.unit,
            c.location,
            c.expected_price,
            c.status,
            c.created_at,
            COALESCE(
                (
                    SELECT SUM(pr.requested_quantity)
                    FROM purchase_requests pr
                    WHERE pr.crop_id = c.id
                      AND pr.status IN ('Pending', 'Accepted', 'Completed')
                ),
                0
            ) AS reserved_qty
        FROM crops c
        JOIN farmers f ON c.farmer_id = f.id
        WHERE c.farmer_id = ?
        ORDER BY c.id DESC
    """
    with get_connection() as conn:
        df = pd.read_sql_query(query, conn, params=(int(farmer_id),))
    if not df.empty:
        df["remaining_qty"] = (df["quantity"] - df["reserved_qty"]).clip(lower=0.0)
    else:
        df["remaining_qty"] = pd.Series(dtype="float64")
    return df


def create_crop_listing(
    farmer_id: int,
    crop_name: str,
    quantity: float,
    unit: str,
    location: str,
    expected_price: float,
) -> int:
    """Insert a new crop listing and return its listing ID."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO crops
                (farmer_id, crop_name, quantity, unit, location, expected_price, status)
            VALUES (?, ?, ?, ?, ?, ?, 'Available')
            """,
            (
                int(farmer_id),
                crop_name.strip(),
                float(quantity),
                unit,
                location.strip(),
                float(expected_price),
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def update_crop_status(
    crop_id: int, new_status: str, farmer_id: int | None = None
) -> bool:
    """Update crop listing status; if farmer_id is supplied, enforce ownership."""
    with get_connection() as conn:
        if farmer_id is not None:
            cursor = conn.execute(
                "UPDATE crops SET status = ? WHERE id = ? AND farmer_id = ?",
                (new_status, int(crop_id), int(farmer_id)),
            )
        else:
            cursor = conn.execute(
                "UPDATE crops SET status = ? WHERE id = ?",
                (new_status, int(crop_id)),
            )
        conn.commit()
        return cursor.rowcount > 0


def create_purchase_request(
    crop_id: int,
    buyer_id: int | None,
    buyer_name: str,
    buyer_phone: str,
    requested_quantity: float,
) -> tuple[bool, str, float]:
    """Atomically validate remaining stock and insert a purchase request.

    Returns (success, error_code, remaining_qty).
    error_code is one of: "", "not_found", "unavailable", "insufficient".
    """
    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        crop = conn.execute(
            """
            SELECT c.id, c.farmer_id, c.quantity, c.status,
                   COALESCE(
                       (
                           SELECT SUM(pr.requested_quantity)
                           FROM purchase_requests pr
                           WHERE pr.crop_id = c.id
                             AND pr.status IN ('Pending', 'Accepted', 'Completed')
                       ),
                       0
                   ) AS reserved_qty
            FROM crops c
            WHERE c.id = ?
            """,
            (int(crop_id),),
        ).fetchone()

        if crop is None:
            conn.rollback()
            return False, "not_found", 0.0

        if crop["status"] != "Available":
            conn.rollback()
            return False, "unavailable", 0.0

        remaining = max(float(crop["quantity"]) - float(crop["reserved_qty"]), 0.0)
        if float(requested_quantity) > remaining:
            conn.rollback()
            return False, "insufficient", remaining

        cursor = conn.execute(
            """
            INSERT INTO purchase_requests
                (crop_id, buyer_id, buyer_name, buyer_phone, requested_quantity, status)
            VALUES (?, ?, ?, ?, ?, 'Pending')
            """,
            (
                int(crop_id),
                int(buyer_id) if buyer_id is not None else None,
                buyer_name.strip(),
                buyer_phone.strip(),
                float(requested_quantity),
            ),
        )
        request_id = int(cursor.lastrowid)

        conn.execute(
            """
            INSERT INTO farmer_notifications
                (farmer_id, purchase_request_id, status, is_read)
            VALUES (?, ?, 'Pending', 0)
            """,
            (int(crop["farmer_id"]), request_id),
        )
        conn.commit()
        return True, "", remaining - float(requested_quantity)


def get_buyer_requests_df(buyer_id: int, buyer_phone: str) -> pd.DataFrame:
    """Return purchase requests submitted by the logged-in buyer."""
    query = """
        SELECT
            pr.id AS request_id,
            c.crop_name,
            c.unit,
            c.expected_price,
            c.location,
            f.name AS farmer_name,
            pr.requested_quantity,
            pr.status,
            pr.created_at
        FROM purchase_requests pr
        JOIN crops c ON pr.crop_id = c.id
        JOIN farmers f ON c.farmer_id = f.id
        WHERE pr.buyer_id = ? OR (pr.buyer_id IS NULL AND pr.buyer_phone = ?)
        ORDER BY pr.id DESC
    """
    with get_connection() as conn:
        return pd.read_sql_query(query, conn, params=(int(buyer_id), buyer_phone.strip()))


def get_farmer_incoming_requests_df(farmer_id: int) -> pd.DataFrame:
    """Return purchase requests received for a farmer's own listings."""
    query = """
        SELECT
            pr.id AS request_id,
            c.id AS listing_id,
            c.crop_name,
            c.unit,
            pr.buyer_name,
            pr.buyer_phone,
            pr.requested_quantity,
            pr.status,
            pr.created_at
        FROM purchase_requests pr
        JOIN crops c ON pr.crop_id = c.id
        WHERE c.farmer_id = ?
        ORDER BY pr.id DESC
    """
    with get_connection() as conn:
        return pd.read_sql_query(query, conn, params=(int(farmer_id),))


def update_purchase_request_status(
    request_id: int, new_status: str, farmer_id: int | None = None
) -> str:
    """Update a purchase request status and notify the farmer.

    Returns one of: "updated", "unchanged", "not_found".
    """
    with get_connection() as conn:
        if farmer_id is not None:
            row = conn.execute(
                """
                SELECT pr.status, c.farmer_id
                FROM purchase_requests pr
                JOIN crops c ON pr.crop_id = c.id
                WHERE pr.id = ? AND c.farmer_id = ?
                """,
                (int(request_id), int(farmer_id)),
            ).fetchone()
        else:
            row = conn.execute(
                """
                SELECT pr.status, c.farmer_id
                FROM purchase_requests pr
                JOIN crops c ON pr.crop_id = c.id
                WHERE pr.id = ?
                """,
                (int(request_id),),
            ).fetchone()

        if row is None:
            return "not_found"
        if row["status"] == new_status:
            return "unchanged"

        conn.execute(
            "UPDATE purchase_requests SET status = ? WHERE id = ?",
            (new_status, int(request_id)),
        )
        conn.execute(
            """
            INSERT INTO farmer_notifications
                (farmer_id, purchase_request_id, status, is_read)
            VALUES (?, ?, ?, 0)
            """,
            (int(row["farmer_id"]), int(request_id), new_status),
        )
        conn.commit()
        return "updated"


def get_farmer_notifications_df(farmer_id: int) -> pd.DataFrame:
    """Return purchase request notifications for a farmer."""
    query = """
        SELECT
            fn.id AS notification_id,
            c.crop_name,
            c.unit,
            pr.buyer_name,
            pr.requested_quantity,
            fn.status,
            fn.is_read,
            fn.created_at
        FROM farmer_notifications fn
        JOIN purchase_requests pr ON fn.purchase_request_id = pr.id
        JOIN crops c ON pr.crop_id = c.id
        WHERE fn.farmer_id = ?
        ORDER BY fn.id DESC
    """
    with get_connection() as conn:
        return pd.read_sql_query(query, conn, params=(int(farmer_id),))


def get_unread_notification_count(farmer_id: int) -> int:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM farmer_notifications WHERE farmer_id = ? AND is_read = 0",
            (int(farmer_id),),
        ).fetchone()
    return int(row[0]) if row else 0


def mark_farmer_notifications_read(farmer_id: int) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE farmer_notifications SET is_read = 1 WHERE farmer_id = ? AND is_read = 0",
            (int(farmer_id),),
        )
        conn.commit()


def create_price_alert(
    crop_name: str,
    unit: str,
    target_price: float,
    condition: str,
    owner_role: str,
    owner_id: int,
) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO price_alerts
                (crop_name, unit, target_price, condition, owner_role, owner_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                crop_name.strip(),
                unit,
                float(target_price),
                condition,
                owner_role,
                int(owner_id),
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_price_alerts_df(owner_role: str, owner_id: int) -> pd.DataFrame:
    query = """
        SELECT id, crop_name, unit, target_price, condition, created_at
        FROM price_alerts
        WHERE owner_role = ? AND owner_id = ?
        ORDER BY id DESC
    """
    with get_connection() as conn:
        return pd.read_sql_query(query, conn, params=(owner_role, int(owner_id)))


def delete_price_alert(alert_id: int, owner_role: str, owner_id: int) -> bool:
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM price_alerts WHERE id = ? AND owner_role = ? AND owner_id = ?",
            (int(alert_id), owner_role, int(owner_id)),
        )
        conn.commit()
        return cursor.rowcount > 0


def get_distinct_crop_names() -> list[str]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT DISTINCT crop_name FROM crops WHERE TRIM(crop_name) != '' ORDER BY crop_name"
        ).fetchall()
    return [row["crop_name"] for row in rows]


# --- Admin queries (explicit allowlists; NEVER select password_hash) ---


def get_admin_farmers_df() -> pd.DataFrame:
    query = """
        SELECT id, name, phone, email, village, account_status, created_at
        FROM farmers
        ORDER BY id DESC
    """
    with get_connection() as conn:
        return pd.read_sql_query(query, conn)


def get_pending_farmers_df() -> pd.DataFrame:
    query = """
        SELECT id, name, phone, email, village, account_status, created_at
        FROM farmers
        WHERE account_status = 'Pending'
        ORDER BY id DESC
    """
    with get_connection() as conn:
        return pd.read_sql_query(query, conn)


def set_farmer_account_status(farmer_id: int, new_status: str) -> bool:
    with get_connection() as conn:
        cursor = conn.execute(
            "UPDATE farmers SET account_status = ? WHERE id = ? AND account_status = 'Pending'",
            (new_status, int(farmer_id)),
        )
        conn.commit()
        return cursor.rowcount > 0


def get_admin_crops_df() -> pd.DataFrame:
    query = """
        SELECT
            c.id AS listing_id,
            f.name AS farmer_name,
            c.crop_name,
            c.quantity,
            c.unit,
            c.location,
            c.expected_price,
            c.status,
            c.created_at
        FROM crops c
        JOIN farmers f ON c.farmer_id = f.id
        ORDER BY c.id DESC
    """
    with get_connection() as conn:
        return pd.read_sql_query(query, conn)


def get_admin_requests_df() -> pd.DataFrame:
    query = """
        SELECT
            pr.id AS request_id,
            pr.buyer_name,
            pr.buyer_phone,
            c.crop_name,
            pr.requested_quantity,
            c.unit,
            f.name AS farmer_name,
            pr.status,
            pr.created_at
        FROM purchase_requests pr
        JOIN crops c ON pr.crop_id = c.id
        JOIN farmers f ON c.farmer_id = f.id
        ORDER BY pr.id DESC
    """
    with get_connection() as conn:
        return pd.read_sql_query(query, conn)


def get_admin_alerts_df() -> pd.DataFrame:
    query = """
        SELECT id, crop_name, unit, target_price, condition, owner_role, owner_id, created_at
        FROM price_alerts
        ORDER BY id DESC
    """
    with get_connection() as conn:
        return pd.read_sql_query(query, conn)
