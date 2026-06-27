"""
Booking System for Hotel Chatbot
Author: Cavin Otieno
Description: Handles room bookings, reservations, and availability checks.
"""

import os
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class BookingService:
    """Manages hotel bookings and reservations."""

    def __init__(self):
        self.rooms = {
            "standard": {
                "name": "Standard Room",
                "description": "Comfortable room with city views, king bed, work desk, and en-suite bathroom.",
                "price_per_night": 150,
                "amenities": ["King Bed", "City View", "Free WiFi", "Mini Bar", "Work Desk"],
                "max_guests": 2
            },
            "deluxe": {
                "name": "Deluxe Room",
                "description": "Spacious room with panoramic views, king bed, sitting area, and luxury bathroom.",
                "price_per_night": 250,
                "amenities": ["King Bed", "Panoramic View", "Free WiFi", "Mini Bar", "Sitting Area", "Bathtub"],
                "max_guests": 2
            },
            "suite": {
                "name": "Executive Suite",
                "description": "Luxurious suite with separate living area, bedroom, and premium amenities.",
                "price_per_night": 450,
                "amenities": ["King Bed", "Living Room", "Panoramic View", "Free WiFi", "Premium Mini Bar", "Jacuzzi", "Butler Service"],
                "max_guests": 4
            },
            "family": {
                "name": "Family Room",
                "description": "Large room perfect for families with connecting rooms and kids' amenities.",
                "price_per_night": 350,
                "amenities": ["Two Beds", "Connecting Room Option", "Kids Corner", "Free WiFi", "Mini Bar"],
                "max_guests": 6
            }
        }

        self.bookings = []
        self._load_bookings()
        logger.info("Booking service initialized")

    def _load_bookings(self):
        """Load existing bookings from file."""
        import json
        bookings_file = "data/bookings.json"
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
            os.makedirs("data", exist_ok=True)
            with open("data/bookings.json", "w") as f:
                json.dump(self.bookings, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save bookings: {e}")

    def check_availability(self, check_in: str, check_out: str, room_type: str = None) -> Dict:
        """Check room availability for given dates."""
        try:
            check_in_date = datetime.strptime(check_in, "%Y-%m-%d")
            check_out_date = datetime.strptime(check_out, "%Y-%m-%d")

            if check_in_date < datetime.now():
                return {"available": False, "error": "Check-in date cannot be in the past"}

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
                    available_rooms.append({
                        "type": room_key,
                        "name": room["name"],
                        "price_per_night": room["price_per_night"],
                        "estimated_total": estimated_price,
                        "available_units": 5 - booked_count
                    })

            return {
                "available": len(available_rooms) > 0,
                "check_in": check_in,
                "check_out": check_out,
                "nights": nights,
                "available_rooms": available_rooms
            }

        except ValueError:
            return {"available": False, "error": "Invalid date format. Use YYYY-MM-DD"}

    def create_booking(self, booking_data: Dict) -> Dict:
        """Create a new booking."""
        required_fields = ["guest_name", "email", "phone", "check_in", "check_out", "room_type"]

        # Validate required fields
        for field in required_fields:
            if field not in booking_data or not booking_data[field]:
                return {"success": False, "error": f"Missing required field: {field}"}

        # Check availability
        availability = self.check_availability(
            booking_data["check_in"],
            booking_data["check_out"],
            booking_data["room_type"]
        )

        if not availability["available"]:
            return {"success": False, "error": availability.get("error", "Room not available")}

        # Create booking
        room = self.rooms.get(booking_data["room_type"], {})
        nights = availability["nights"]

        booking = {
            "id": f"BK{datetime.now().strftime('%Y%m%d%H%M%S')}",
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
            "created_at": datetime.now().isoformat()
        }

        self.bookings.append(booking)
        self._save_bookings()

        logger.info(f"Booking created: {booking['id']} for {booking_data['guest_name']}")

        return {
            "success": True,
            "booking": booking,
            "message": f"Booking request received! Your booking ID is {booking['id']}. "
                      f"Our reservations team will contact you at {booking_data['email']} within 24 hours to confirm."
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
                      f"A confirmation will be sent to {email}."
        }

    def get_room_types(self) -> List[Dict]:
        """Get all available room types."""
        return [
            {**room, "type": key}
            for key, room in self.rooms.items()
        ]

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