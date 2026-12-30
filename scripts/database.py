"""
Database Module for Sarova Hilltop Hotel Chatbot
Author: Cavin Otieno
Description: SQLite database for persistent storage of conversations, analytics, and bookings.
"""

import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path

# Database path, resolved against the project root so the app can be
# started from any working directory.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = os.environ.get("DATABASE_PATH", str(PROJECT_ROOT / "data" / "chatbot.db"))


def get_db():
    """Get database connection."""
    db_dir = os.path.dirname(DB_PATH)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize database schema."""
    conn = get_db()
    cursor = conn.cursor()

    # Conversations table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            user_id TEXT,
            role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
            message TEXT NOT NULL,
            sentiment TEXT,
            language TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Analytics table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analytics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            user_id TEXT,
            query TEXT NOT NULL,
            response TEXT,
            sentiment TEXT,
            language TEXT,
            response_time_ms INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Bookings table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_id TEXT UNIQUE NOT NULL,
            guest_name TEXT NOT NULL,
            guest_email TEXT,
            guest_phone TEXT,
            room_type TEXT NOT NULL,
            check_in DATE NOT NULL,
            check_out DATE NOT NULL,
            guests INTEGER DEFAULT 1,
            special_requests TEXT,
            status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'confirmed', 'cancelled', 'completed')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Users table (for future authentication)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            name TEXT,
            phone TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create indexes
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_conversations_session ON conversations(session_id)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_analytics_session ON analytics(session_id)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_analytics_created ON analytics(created_at)"
    )
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_bookings_status ON bookings(status)")
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_bookings_dates ON bookings(check_in, check_out)"
    )

    conn.commit()
    conn.close()
    print(f"Database initialized at {DB_PATH}")


def save_conversation(
    session_id, user_id, role, message, sentiment=None, language=None
):
    """Save a conversation message."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO conversations (session_id, user_id, role, message, sentiment, language)
        VALUES (?, ?, ?, ?, ?, ?)
    """,
        (session_id, user_id, role, message, sentiment, language),
    )

    conn.commit()
    conn.close()


def get_conversation_history(session_id, limit=50):
    """Get conversation history for a session."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT role, message, sentiment, language, created_at
        FROM conversations
        WHERE session_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT ?
    """,
        (session_id, limit),
    )

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in reversed(rows)]


def save_analytics(
    session_id, user_id, query, response, sentiment, language, response_time_ms
):
    """Save analytics data."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO analytics (session_id, user_id, query, response, sentiment, language, response_time_ms)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """,
        (session_id, user_id, query, response, sentiment, language, response_time_ms),
    )

    conn.commit()
    conn.close()


def get_analytics_summary(days=30):
    """Get analytics summary for the specified number of days."""
    conn = get_db()
    cursor = conn.cursor()

    # Total conversations. Both totals are derived from the analytics table
    # so that they stay consistent with the sentiment, language and trend
    # breakdowns reported alongside them.
    cursor.execute(
        """
        SELECT COUNT(DISTINCT session_id) as total_sessions
        FROM analytics
        WHERE created_at >= datetime('now', '-' || ? || ' days')
    """,
        (days,),
    )
    total_sessions = cursor.fetchone()["total_sessions"]

    # Total messages (one analytics row per guest exchange)
    cursor.execute(
        """
        SELECT COUNT(*) as total_messages
        FROM analytics
        WHERE created_at >= datetime('now', '-' || ? || ' days')
    """,
        (days,),
    )
    total_messages = cursor.fetchone()["total_messages"]

    # Sentiment breakdown
    cursor.execute(
        """
        SELECT sentiment, COUNT(*) as count
        FROM analytics
        WHERE created_at >= datetime('now', '-' || ? || ' days')
        AND sentiment IS NOT NULL
        GROUP BY sentiment
    """,
        (days,),
    )
    sentiment_data = {row["sentiment"]: row["count"] for row in cursor.fetchall()}

    # Language breakdown
    cursor.execute(
        """
        SELECT language, COUNT(*) as count
        FROM analytics
        WHERE created_at >= datetime('now', '-' || ? || ' days')
        AND language IS NOT NULL
        GROUP BY language
    """,
        (days,),
    )
    language_data = {row["language"]: row["count"] for row in cursor.fetchall()}

    # Top queries
    cursor.execute(
        """
        SELECT query, COUNT(*) as count
        FROM analytics
        WHERE created_at >= datetime('now', '-' || ? || ' days')
        GROUP BY query
        ORDER BY count DESC
        LIMIT 10
    """,
        (days,),
    )
    top_queries = [
        {"query": row["query"], "count": row["count"]} for row in cursor.fetchall()
    ]

    # Daily trends
    cursor.execute(
        """
        SELECT DATE(created_at) as date, COUNT(*) as count
        FROM analytics
        WHERE created_at >= datetime('now', '-' || ? || ' days')
        GROUP BY DATE(created_at)
        ORDER BY date
    """,
        (days,),
    )
    daily_trends = [
        {"date": row["date"], "count": row["count"]} for row in cursor.fetchall()
    ]

    conn.close()

    return {
        "total_sessions": total_sessions,
        "total_messages": total_messages,
        "sentiment_breakdown": sentiment_data,
        "language_breakdown": language_data,
        "top_queries": top_queries,
        "daily_trends": daily_trends,
    }


def save_booking(
    booking_id,
    guest_name,
    guest_email,
    guest_phone,
    room_type,
    check_in,
    check_out,
    guests,
    special_requests,
):
    """Save a booking."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO bookings (booking_id, guest_name, guest_email, guest_phone, room_type, check_in, check_out, guests, special_requests)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
        (
            booking_id,
            guest_name,
            guest_email,
            guest_phone,
            room_type,
            check_in,
            check_out,
            guests,
            special_requests,
        ),
    )

    conn.commit()
    conn.close()


def get_booking(booking_id):
    """Get booking by ID."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM bookings WHERE booking_id = ?", (booking_id,))
    row = cursor.fetchone()
    conn.close()

    return dict(row) if row else None


def update_booking_status(booking_id, status):
    """Update booking status."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE bookings
        SET status = ?, updated_at = CURRENT_TIMESTAMP
        WHERE booking_id = ?
    """,
        (status, booking_id),
    )

    conn.commit()
    conn.close()


def get_available_rooms(check_in, check_out, room_type=None):
    """Check room availability (simplified)."""
    conn = get_db()
    cursor = conn.cursor()

    if room_type:
        # Check specific room type
        cursor.execute(
            """
            SELECT COUNT(*) as booked
            FROM bookings
            WHERE room_type = ?
            AND status IN ('pending', 'confirmed')
            AND (
                (check_in <= ? AND check_out > ?) OR
                (check_in < ? AND check_out >= ?) OR
                (check_in >= ? AND check_out <= ?)
            )
        """,
            (room_type, check_out, check_in, check_out, check_in, check_in, check_out),
        )
    else:
        # Check all rooms
        cursor.execute(
            """
            SELECT room_type, COUNT(*) as booked
            FROM bookings
            WHERE status IN ('pending', 'confirmed')
            AND (
                (check_in <= ? AND check_out > ?) OR
                (check_in < ? AND check_out >= ?) OR
                (check_in >= ? AND check_out <= ?)
            )
            GROUP BY room_type
        """,
            (check_out, check_in, check_out, check_in, check_in, check_out),
        )

    result = cursor.fetchall()
    conn.close()

    # Room capacities
    room_capacity = {"standard": 10, "deluxe": 8, "suite": 5, "family": 3}

    if room_type:
        booked = result[0]["booked"] if result else 0
        available = room_capacity.get(room_type, 5) - booked
        return {"room_type": room_type, "available": max(0, available)}
    else:
        availability = {}
        for rt, capacity in room_capacity.items():
            booked = next((r["booked"] for r in result if r["room_type"] == rt), 0)
            availability[rt] = max(0, capacity - booked)
        return availability


def init_database():
    """Initialize database if it doesn't exist."""
    if not os.path.exists(DB_PATH):
        init_db()
    else:
        # Ensure tables exist (for existing databases)
        init_db()


if __name__ == "__main__":
    init_database()
    print("Database module ready!")
