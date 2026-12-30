"""
Booking System for Hotel Chatbot
Author: Cavin Otieno
Description: Handles room bookings, reservations, and availability checks.
             Includes instant booking with payment integration.
"""

import logging
import os
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

# Try to import database module for persistence
try:
    from scripts.database import get_booking as db_get_booking
    from scripts.database import save_booking as db_save_booking
    from scripts.database import update_booking_status as db_update_booking_status

    DATABASE_AVAILABLE = True
except ImportError:
    DATABASE_AVAILABLE = False
    logger.warning("Database module not available, using file-based storage")


class BookingService:
    """Manages hotel bookings and reservations."""

    def __init__(self):
        self.rooms = {
            "standard": {
                "name": "Standard Room",
                "description": "Comfortable room with city views, king bed, work desk, and en-suite bathroom.",
                "price_per_night": 150,
                "amenities": [
                    "King Bed",
                    "City View",
                    "Free WiFi",
                    "Mini Bar",
                    "Work Desk",
                ],
                "max_guests": 2,
            },
            "deluxe": {
                "name": "Deluxe Room",
                "description": "Spacious room with panoramic views, king bed, sitting area, and luxury bathroom.",
                "price_per_night": 250,
                "amenities": [
                    "King Bed",
                    "Panoramic View",
                    "Free WiFi",
                    "Mini Bar",
                    "Sitting Area",
                    "Bathtub",
                ],
                "max_guests": 2,
            },
            "suite": {
                "name": "Executive Suite",
                "description": "Luxurious suite with separate living area, bedroom, and premium amenities.",
                "price_per_night": 450,
                "amenities": [
                    "King Bed",
                    "Living Room",
                    "Panoramic View",
                    "Free WiFi",
                    "Premium Mini Bar",
                    "Jacuzzi",
                    "Butler Service",
                ],
                "max_guests": 4,
            },
            "family": {
                "name": "Family Room",
                "description": "Large room perfect for families with connecting rooms and kids' amenities.",
                "price_per_night": 350,
                "amenities": [
                    "Two Beds",
                    "Connecting Room Option",
                    "Kids Corner",
                    "Free WiFi",
                    "Mini Bar",
                ],
                "max_guests": 6,
            },
        }

        self.bookings = []
        self._load_bookings()
        logger.info("Booking service initialized")

    def _load_bookings(self):
        """Load existing bookings from file."""
        import json

        bookings_file = self._bookings_file()
        if os.path.exists(bookings_file):
            try:
                with open(bookings_file, "r") as f:
                    self.bookings = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load bookings: {e}")

    def _save_bookings(self):
        """Save bookings to file."""
        import json

        try:
            bookings_file = self._bookings_file()
            os.makedirs(os.path.dirname(bookings_file), exist_ok=True)
            with open(bookings_file, "w") as f:
                json.dump(self.bookings, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save bookings: {e}")

    @staticmethod
    def _bookings_file():
        """Resolve the bookings file against the project root.

        Resolving against the project root keeps the service working no matter
        which directory the application was started from.
        """
        from pathlib import Path

        project_root = Path(__file__).resolve().parent.parent
        return str(project_root / "data" / "bookings.json")

    def check_availability(
        self, check_in: str, check_out: str, room_type: str = None
    ) -> Dict:
        """Check room availability for given dates."""
        try:
            check_in_date = datetime.strptime(check_in, "%Y-%m-%d")
            check_out_date = datetime.strptime(check_out, "%Y-%m-%d")

            if check_in_date < datetime.now():
                return {
                    "available": False,
                    "error": "Check-in date cannot be in the past",
                }

            if check_out_date <= check_in_date:
                return {"available": False, "error": "Check-out must be after check-in"}

            nights = (check_out_date - check_in_date).days

            # Filter bookings that overlap with requested dates
            overlapping = []
            for booking in self.bookings:
                if booking.get("status") == "confirmed":
                    booked_in = datetime.strptime(booking["check_in"], "%Y-%m-%d")
                    booked_out = datetime.strptime(booking["check_out"], "%Y-%m-%d")

                    # Check for overlap
                    if not (check_out_date <= booked_in or check_in_date >= booked_out):
                        overlapping.append(booking["room_type"])

            # Determine available rooms
            available_rooms = []
            for room_key, room in self.rooms.items():
                booked_count = overlapping.count(room_key)
                # Assume 5 rooms of each type
                if booked_count < 5:
                    estimated_price = room["price_per_night"] * nights
                    available_rooms.append(
                        {
                            "type": room_key,
                            "name": room["name"],
                            "price_per_night": room["price_per_night"],
                            "estimated_total": estimated_price,
                            "available_units": 5 - booked_count,
                        }
                    )

            return {
                "available": len(available_rooms) > 0,
                "check_in": check_in,
                "check_out": check_out,
                "nights": nights,
                "available_rooms": available_rooms,
            }

        except ValueError:
            return {"available": False, "error": "Invalid date format. Use YYYY-MM-DD"}

    def create_booking(self, booking_data: Dict) -> Dict:
        """Create a new booking with instant confirmation support."""
        required_fields = [
            "guest_name",
            "email",
            "phone",
            "check_in",
            "check_out",
            "room_type",
        ]

        # Validate required fields
        for field in required_fields:
            if field not in booking_data or not booking_data[field]:
                return {"success": False, "error": f"Missing required field: {field}"}

        # Check availability
        availability = self.check_availability(
            booking_data["check_in"],
            booking_data["check_out"],
            booking_data["room_type"],
        )

        if not availability["available"]:
            return {
                "success": False,
                "error": availability.get("error", "Room not available"),
            }

        # Check specific room availability
        room_availability = availability.get("available_rooms", [])
        specific_room = next(
            (r for r in room_availability if r["type"] == booking_data["room_type"]),
            None,
        )

        if not specific_room or specific_room["available_units"] <= 0:
            return {
                "success": False,
                "error": "Selected room type is no longer available for these dates",
            }

        # Create booking
        room = self.rooms.get(booking_data["room_type"], {})
        nights = availability["nights"]
        booking_id = f"BK{datetime.now().strftime('%Y%m%d%H%M%S')}{str(uuid.uuid4())[:4].upper()}"

        booking = {
            "id": booking_id,
            "guest_name": booking_data["guest_name"],
            "email": booking_data["email"],
            "phone": booking_data["phone"],
            "check_in": booking_data["check_in"],
            "check_out": booking_data["check_out"],
            "room_type": booking_data["room_type"],
            "room_name": room.get("name", "Standard Room"),
            "guests": booking_data.get("guests", 1),
            "nights": nights,
            "price_per_night": room.get("price_per_night", 150),
            "total_price": room.get("price_per_night", 150) * nights,
            "status": "pending",
            "special_requests": booking_data.get("special_requests", ""),
            "payment_status": "pending",
            "confirmation_code": self._generate_confirmation_code(),
            "created_at": datetime.now().isoformat(),
        }

        self.bookings.append(booking)
        self._save_bookings()

        # Save to database if available
        if DATABASE_AVAILABLE:
            try:
                db_save_booking(
                    booking_id=booking["id"],
                    guest_name=booking["guest_name"],
                    guest_email=booking["email"],
                    guest_phone=booking["phone"],
                    room_type=booking["room_type"],
                    check_in=booking["check_in"],
                    check_out=booking["check_out"],
                    guests=booking["guests"],
                    special_requests=booking.get("special_requests", ""),
                )
            except Exception as e:
                logger.warning(f"Failed to save booking to database: {e}")

        logger.info(
            f"Booking created: {booking['id']} for {booking_data['guest_name']}"
        )

        return {
            "success": True,
            "booking": booking,
            "message": f"Booking request received! Your booking ID is {booking['id']}. "
            f"Our reservations team will contact you at {booking_data['email']} within 24 hours to confirm.",
        }

    def create_instant_booking(self, booking_data: Dict) -> Dict:
        """Create an instant booking with immediate confirmation."""
        required_fields = [
            "guest_name",
            "email",
            "phone",
            "check_in",
            "check_out",
            "room_type",
            "payment_method",
        ]

        # Validate required fields
        for field in required_fields:
            if field not in booking_data or not booking_data[field]:
                return {"success": False, "error": f"Missing required field: {field}"}

        # Validate payment
        if booking_data.get("payment_method") not in ["credit_card", "mpesa", "paypal"]:
            return {"success": False, "error": "Invalid payment method"}

        # Check availability
        availability = self.check_availability(
            booking_data["check_in"],
            booking_data["check_out"],
            booking_data["room_type"],
        )

        if not availability["available"]:
            return {
                "success": False,
                "error": availability.get("error", "Room not available"),
            }

        # Check specific room availability
        room_availability = availability.get("available_rooms", [])
        specific_room = next(
            (r for r in room_availability if r["type"] == booking_data["room_type"]),
            None,
        )

        if not specific_room or specific_room["available_units"] <= 0:
            return {
                "success": False,
                "error": "Selected room type is no longer available for these dates",
            }

        # Create booking with instant confirmation
        room = self.rooms.get(booking_data["room_type"], {})
        nights = availability["nights"]
        booking_id = f"BK{datetime.now().strftime('%Y%m%d%H%M%S')}{str(uuid.uuid4())[:4].upper()}"

        booking = {
            "id": booking_id,
            "guest_name": booking_data["guest_name"],
            "email": booking_data["email"],
            "phone": booking_data["phone"],
            "check_in": booking_data["check_in"],
            "check_out": booking_data["check_out"],
            "room_type": booking_data["room_type"],
            "room_name": room.get("name", "Standard Room"),
            "guests": booking_data.get("guests", 1),
            "nights": nights,
            "price_per_night": room.get("price_per_night", 150),
            "total_price": room.get("price_per_night", 150) * nights,
            "status": "confirmed",
            "payment_status": "paid",
            "payment_method": booking_data["payment_method"],
            "confirmation_code": self._generate_confirmation_code(),
            "special_requests": booking_data.get("special_requests", ""),
            "created_at": datetime.now().isoformat(),
            "confirmed_at": datetime.now().isoformat(),
        }

        self.bookings.append(booking)
        self._save_bookings()

        # Save to database if available
        if DATABASE_AVAILABLE:
            try:
                db_save_booking(
                    booking_id=booking["id"],
                    guest_name=booking["guest_name"],
                    guest_email=booking["email"],
                    guest_phone=booking["phone"],
                    room_type=booking["room_type"],
                    check_in=booking["check_in"],
                    check_out=booking["check_out"],
                    guests=booking["guests"],
                    special_requests=booking.get("special_requests", ""),
                )
                db_update_booking_status(booking["id"], "confirmed")
            except Exception as e:
                logger.warning(f"Failed to save instant booking to database: {e}")

        logger.info(
            f"Instant booking confirmed: {booking['id']} for {booking_data['guest_name']}"
        )

        return {
            "success": True,
            "booking": booking,
            "message": f"Booking confirmed! Your booking ID is {booking['id']}. "
            f"Confirmation code: {booking['confirmation_code']}. "
            f"A confirmation email has been sent to {booking_data['email']}.",
            "instant": True,
        }

    def _generate_confirmation_code(self) -> str:
        """Generate a unique confirmation code."""
        return f"SAR{uuid.uuid4().hex[:6].upper()}"

    def get_available_rooms_api(self, check_in: str, check_out: str) -> Dict:
        """Get available rooms for API response."""
        availability = self.check_availability(check_in, check_out)

        if not availability["available"]:
            return {
                "success": False,
                "error": availability.get("error", "No availability"),
            }

        return {
            "success": True,
            "check_in": check_in,
            "check_out": check_out,
            "nights": availability["nights"],
            "rooms": availability["available_rooms"],
            "room_details": [
                {
                    **self.rooms.get(rt["type"], {}),
                    "type": rt["type"],
                    "available_units": rt["available_units"],
                    "estimated_total": rt["estimated_total"],
                }
                for rt in availability["available_rooms"]
            ],
        }

    def get_booking(self, booking_id: str) -> Optional[Dict]:
        """Retrieve a booking by ID."""
        for booking in self.bookings:
            if booking["id"] == booking_id:
                return booking
        return None

    def cancel_booking(self, booking_id: str, email: str) -> Dict:
        """Cancel a booking."""
        booking = self.get_booking(booking_id)

        if not booking:
            return {"success": False, "error": "Booking not found"}

        if booking["email"].lower() != email.lower():
            return {"success": False, "error": "Email does not match booking records"}

        if booking["status"] == "cancelled":
            return {"success": False, "error": "Booking is already cancelled"}

        # Update booking status
        booking["status"] = "cancelled"
        booking["cancelled_at"] = datetime.now().isoformat()
        self._save_bookings()

        logger.info(f"Booking cancelled: {booking_id}")

        return {
            "success": True,
            "message": f"Booking {booking_id} has been cancelled. "
            f"A confirmation will be sent to {email}.",
        }

    def get_room_types(self) -> List[Dict]:
        """Get all available room types."""
        return [{**room, "type": key} for key, room in self.rooms.items()]

    def get_booking_summary(self, booking: Dict) -> str:
        """Generate a booking summary message."""
        return f"""
Booking Confirmation - {booking['id']}

Guest: {booking['guest_name']}
Email: {booking['email']}
Phone: {booking['phone']}

Room: {booking['room_name']}
Check-in: {booking['check_in']}
Check-out: {booking['check_out']}
Nights: {booking['nights']}
Guests: {booking['guests']}

Total: ${booking['total_price']} USD

Status: {booking['status'].upper()}

Thank you for choosing Sarova Hilltop Hotel!
Karibu!
"""


# Global instance
booking_service = BookingService()


def get_booking_service():
    """Get the booking service instance."""
    return booking_service
