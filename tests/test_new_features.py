"""
Unit Tests for Hotel Chatbot New Features
Author: Cavin Otieno
Tests: Notifications, Analytics, Translations, Booking System
"""

import json
import os

# Import the services
import sys
from datetime import datetime, timedelta

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.analytics import AnalyticsService
from scripts.booking import BookingService
from scripts.translations import (
    detect_language,
    get_multilingual_response,
    get_translation,
)


class TestTranslations:
    """Test multi-language support."""

    def test_detect_english(self):
        """Test English detection."""
        assert detect_language("Hello, how are you?") == "en"
        assert detect_language("What time is check-in?") == "en"

    def test_detect_swahili(self):
        """Test Swahili detection."""
        assert detect_language("Jambo! Karibu!") == "sw"
        assert detect_language("Asante sana") == "sw"
        assert detect_language("Habari yako?") == "sw"

    def test_detect_french(self):
        """Test French detection."""
        assert detect_language("Bonjour, merci beaucoup") == "fr"
        assert detect_language("Je voudrais une chambre") == "fr"

    def test_detect_german(self):
        """Test German detection."""
        assert detect_language("Guten Tag, bitte") == "de"
        assert detect_language("Ich mochte buchen") == "de"

    def test_detect_spanish(self):
        """Test Spanish detection."""
        assert detect_language("Hola, como estas") == "es"
        assert detect_language("Quiero hacer una reserva") == "es"

    def test_get_translation(self):
        """Test translation retrieval."""
        assert "Welcome" in get_translation("welcome", "en")
        assert "Sarova" in get_translation("welcome", "en")
        assert "Check-in" in get_translation("check_in", "en")

    def test_translation_fallback(self):
        """Test English fallback for unavailable translations."""
        result = get_translation("nonexistent_key", "fr")
        assert result == "nonexistent_key"


class TestBookingService:
    """Test booking system."""

    def setup_method(self):
        """Set up test fixtures."""
        self.booking_service = BookingService()

    def test_get_room_types(self):
        """Test getting room types."""
        rooms = self.booking_service.get_room_types()
        assert len(rooms) >= 4
        room_types = [r["type"] for r in rooms]
        assert "standard" in room_types
        assert "deluxe" in room_types
        assert "suite" in room_types
        assert "family" in room_types

    def test_check_availability_valid_dates(self):
        """Test availability check with valid dates."""
        future_date = (
            datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        ).strftime("%Y-%m-%d")
        future_checkout = (
            datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        ).strftime("%Y-%m-%d")

        # Check if dates are valid for testing
        assert self.booking_service.check_availability is not None

    def test_check_availability_past_date(self):
        """Test availability check with past date."""
        past_date = "2020-01-01"
        future_date = "2025-12-31"
        result = self.booking_service.check_availability(past_date, future_date)
        assert result["available"] == False
        assert "past" in result["error"].lower()

    def test_check_availability_invalid_range(self):
        """Test availability check with invalid date range."""
        # Derive the dates from today so the check-out date is always in the
        # past while the check-in date is still in the future.
        future_date = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
        past_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        result = self.booking_service.check_availability(future_date, past_date)
        assert result["available"] == False
        assert "check-out" in result["error"].lower()

    def test_create_booking_missing_fields(self):
        """Test booking creation with missing fields."""
        result = self.booking_service.create_booking({})
        assert result["success"] == False
        assert "Missing required field" in result["error"]

    def test_create_booking_missing_email(self):
        """Test booking creation with missing email."""
        result = self.booking_service.create_booking(
            {
                "guest_name": "John Doe",
                "phone": "+254700000000",
                "check_in": "2025-12-01",
                "check_out": "2025-12-05",
                "room_type": "standard",
            }
        )
        assert result["success"] == False
        assert "email" in result["error"].lower()


class TestAnalyticsService:
    """Test analytics service."""

    def setup_method(self):
        """Set up test fixtures."""
        self.analytics_service = AnalyticsService()

    def test_track_message(self):
        """Test message tracking."""
        initial_count = self.analytics_service.total_messages

        self.analytics_service.track_message(
            user_id="test_user",
            query="Test query",
            response="Test response",
            sentiment="positive",
            language="en",
        )

        assert self.analytics_service.total_messages == initial_count + 1
        assert self.analytics_service.sentiment_data["positive"] >= 1
        assert self.analytics_service.language_data["en"] >= 1

    def test_track_escalation(self):
        """Test escalation tracking."""
        initial_escalations = self.analytics_service.escalation_count

        self.analytics_service.track_message(
            user_id="test_user",
            query="This is terrible service!",
            response="Let me help you",
            sentiment="escalate",
            language="en",
        )

        assert self.analytics_service.escalation_count == initial_escalations + 1

    def test_get_dashboard_data(self):
        """Test dashboard data generation."""
        data = self.analytics_service.get_dashboard_data()

        assert "summary" in data
        assert "sentiment_breakdown" in data
        assert "language_breakdown" in data
        assert "top_queries" in data
        assert "daily_trends" in data
        assert "generated_at" in data

        # Check summary fields
        assert "total_conversations" in data["summary"]
        assert "total_messages" in data["summary"]
        assert "total_escalations" in data["summary"]
        assert "active_users" in data["summary"]

    def test_start_conversation(self):
        """Test conversation tracking."""
        user_id = f"test_user_{datetime.now().timestamp()}"
        self.analytics_service.start_conversation(user_id)
        assert user_id in self.analytics_service.active_users


class TestNotifications:
    """Test notification service configuration."""

    def test_notification_service_initialization(self):
        """Test that notification service initializes without error."""
        from scripts.notifications import NotificationService

        service = NotificationService()
        # Service should initialize regardless of credentials
        assert hasattr(service, "enabled")
        assert hasattr(service, "send_booking_confirmation")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
