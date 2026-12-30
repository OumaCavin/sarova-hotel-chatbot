"""
Database Unit Tests for Sarova Hotel Chatbot
Author: Cavin Otieno
Description: Comprehensive test suite for SQLite database module.
"""

import os
import shutil
import sys
import tempfile
from datetime import datetime, timedelta

import pytest

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Set test database path before importing database module
test_db_path = tempfile.mktemp(suffix=".db")


class TestDatabaseInit:
    """Test cases for database initialization."""

    def test_init_db_creates_tables(self):
        """Test that database tables are created correctly."""
        # Reset database path for testing
        import scripts.database as db

        original_path = db.DB_PATH
        db.DB_PATH = test_db_path

        try:
            db.init_db()

            # Verify tables exist by querying sqlite_master
            conn = db.get_db()
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            conn.close()

            assert "conversations" in tables
            assert "analytics" in tables
            assert "bookings" in tables
            assert "users" in tables
        finally:
            db.DB_PATH = original_path
            if os.path.exists(test_db_path):
                os.remove(test_db_path)

    def test_init_db_creates_indexes(self):
        """Test that database indexes are created."""
        import scripts.database as db

        original_path = db.DB_PATH
        db.DB_PATH = test_db_path

        try:
            db.init_db()

            conn = db.get_db()
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='index'")
            indexes = [row[0] for row in cursor.fetchall()]
            conn.close()

            assert len(indexes) >= 5  # At least 5 indexes
        finally:
            db.DB_PATH = original_path
            if os.path.exists(test_db_path):
                os.remove(test_db_path)


class TestConversations:
    """Test cases for conversation operations."""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Set up test database for each test."""
        import scripts.database as db

        self.db = db
        original_path = db.DB_PATH
        db.DB_PATH = test_db_path
        db.init_db()
        yield
        db.DB_PATH = original_path
        if os.path.exists(test_db_path):
            os.remove(test_db_path)

    def test_save_conversation_user(self):
        """Test saving a user conversation message."""
        self.db.save_conversation(
            session_id="test-session-1",
            user_id="user-123",
            role="user",
            message="Hello, I need help with booking",
            sentiment="neutral",
            language="en",
        )

        history = self.db.get_conversation_history("test-session-1")
        assert len(history) == 1
        assert history[0]["role"] == "user"
        assert history[0]["message"] == "Hello, I need help with booking"
        assert history[0]["sentiment"] == "neutral"

    def test_save_conversation_assistant(self):
        """Test saving an assistant conversation message."""
        self.db.save_conversation(
            session_id="test-session-1",
            user_id="user-123",
            role="assistant",
            message="How can I assist you today?",
            sentiment="neutral",
            language="en",
        )

        history = self.db.get_conversation_history("test-session-1")
        assert len(history) == 1
        assert history[0]["role"] == "assistant"

    def test_get_conversation_history_order(self):
        """Test that conversation history is returned in chronological order."""
        self.db.save_conversation("session-1", "user-1", "user", "First message")
        self.db.save_conversation("session-1", "user-1", "assistant", "First response")
        self.db.save_conversation("session-1", "user-1", "user", "Second message")

        history = self.db.get_conversation_history("session-1")
        assert len(history) == 3
        assert history[0]["message"] == "First message"
        assert history[1]["message"] == "First response"
        assert history[2]["message"] == "Second message"

    def test_get_conversation_history_limit(self):
        """Test that conversation history respects limit parameter."""
        for i in range(10):
            self.db.save_conversation(
                f"session-limit", "user-1", "user", f"Message {i}"
            )

        history = self.db.get_conversation_history("session-limit", limit=5)
        assert len(history) == 5

    def test_get_conversation_history_empty(self):
        """Test getting history for non-existent session."""
        history = self.db.get_conversation_history("non-existent-session")
        assert len(history) == 0


class TestAnalytics:
    """Test cases for analytics operations."""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Set up test database for each test."""
        import scripts.database as db

        self.db = db
        original_path = db.DB_PATH
        db.DB_PATH = test_db_path
        db.init_db()
        yield
        db.DB_PATH = original_path
        if os.path.exists(test_db_path):
            os.remove(test_db_path)

    def test_save_analytics(self):
        """Test saving analytics data."""
        self.db.save_analytics(
            session_id="analytics-session-1",
            user_id="user-123",
            query="What is the check-in time?",
            response="Check-in is at 2:00 PM",
            sentiment="neutral",
            language="en",
            response_time_ms=250,
        )

        summary = self.db.get_analytics_summary()
        assert summary["total_messages"] >= 1

    def test_get_analytics_summary(self):
        """Test getting analytics summary."""
        # Add some test data
        self.db.save_analytics("s1", "u1", "Q1", "A1", "positive", "en", 100)
        self.db.save_analytics("s1", "u1", "Q2", "A2", "neutral", "swahili", 150)

        summary = self.db.get_analytics_summary()

        assert "total_sessions" in summary
        assert "total_messages" in summary
        assert "sentiment_breakdown" in summary
        assert "language_breakdown" in summary
        assert "top_queries" in summary
        assert "daily_trends" in summary

    def test_sentiment_breakdown(self):
        """Test sentiment breakdown in analytics."""
        self.db.save_analytics("s1", "u1", "Good", "A", "positive", "en", 100)
        self.db.save_analytics("s2", "u2", "Bad", "B", "negative", "en", 100)
        self.db.save_analytics("s3", "u3", "Okay", "C", "neutral", "en", 100)

        summary = self.db.get_analytics_summary()

        assert "positive" in summary["sentiment_breakdown"]
        assert "negative" in summary["sentiment_breakdown"]
        assert "neutral" in summary["sentiment_breakdown"]


class TestBookings:
    """Test cases for booking operations."""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Set up test database for each test."""
        import scripts.database as db

        self.db = db
        original_path = db.DB_PATH
        db.DB_PATH = test_db_path
        db.init_db()
        yield
        db.DB_PATH = original_path
        if os.path.exists(test_db_path):
            os.remove(test_db_path)

    def test_save_booking(self):
        """Test saving a booking."""
        self.db.save_booking(
            booking_id="BK001",
            guest_name="John Doe",
            guest_email="john@example.com",
            guest_phone="+254712345678",
            room_type="deluxe",
            check_in="2024-12-01",
            check_out="2024-12-05",
            guests=2,
            special_requests="Late check-in",
        )

        booking = self.db.get_booking("BK001")
        assert booking is not None
        assert booking["guest_name"] == "John Doe"
        assert booking["room_type"] == "deluxe"
        assert booking["status"] == "pending"

    def test_get_booking_not_found(self):
        """Test getting non-existent booking."""
        booking = self.db.get_booking("NONEXISTENT")
        assert booking is None

    def test_update_booking_status(self):
        """Test updating booking status."""
        self.db.save_booking(
            booking_id="BK002",
            guest_name="Jane Doe",
            guest_email="jane@example.com",
            guest_phone="+254712345679",
            room_type="suite",
            check_in="2024-12-10",
            check_out="2024-12-15",
            guests=2,
            special_requests="",
        )

        self.db.update_booking_status("BK002", "confirmed")
        booking = self.db.get_booking("BK002")
        assert booking["status"] == "confirmed"

    def test_get_available_rooms(self):
        """Test checking room availability."""
        availability = self.db.get_available_rooms("2024-12-01", "2024-12-05")

        assert "standard" in availability
        assert "deluxe" in availability
        assert "suite" in availability
        assert "family" in availability

    def test_get_available_rooms_specific_type(self):
        """Test checking specific room availability."""
        result = self.db.get_available_rooms("2024-12-01", "2024-12-05", "deluxe")

        assert result["room_type"] == "deluxe"
        assert "available" in result


class TestDatabaseConcurrency:
    """Test cases for database concurrency and edge cases."""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Set up test database for each test."""
        import scripts.database as db

        self.db = db
        original_path = db.DB_PATH
        db.DB_PATH = test_db_path
        db.init_db()
        yield
        db.DB_PATH = original_path
        if os.path.exists(test_db_path):
            os.remove(test_db_path)

    def test_multiple_sessions(self):
        """Test handling multiple concurrent sessions."""
        self.db.save_conversation("session-A", "user-A", "user", "Message A")
        self.db.save_conversation("session-B", "user-B", "user", "Message B")
        self.db.save_conversation("session-A", "user-A", "user", "Message A2")

        history_A = self.db.get_conversation_history("session-A")
        history_B = self.db.get_conversation_history("session-B")

        assert len(history_A) == 2
        assert len(history_B) == 1

    def test_unicode_content(self):
        """Test handling Unicode content."""
        self.db.save_conversation(
            "unicode-session",
            "user-unicode",
            "user",
            "Karibu sana! Jambo!",
            language="swahili",
        )

        history = self.db.get_conversation_history("unicode-session")
        assert history[0]["message"] == "Karibu sana! Jambo!"

    def test_empty_message(self):
        """Test handling empty messages."""
        self.db.save_conversation("session-empty", "user-empty", "user", "")
        history = self.db.get_conversation_history("session-empty")
        assert len(history) == 1
        assert history[0]["message"] == ""

    def test_long_message(self):
        """Test handling long messages."""
        long_message = "A" * 5000
        self.db.save_conversation("session-long", "user-long", "user", long_message)
        history = self.db.get_conversation_history("session-long")
        # SQLite can store up to 1GB, but we don't limit
        assert len(history) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=scripts.database", "--cov-report=html"])
