"""
WhatsApp/SMS Notification Service for Hotel Chatbot
Author: Cavin Otieno
Description: Sends WhatsApp and SMS notifications using Twilio API.
"""

import logging
import os
from datetime import datetime

logger = logging.getLogger(__name__)


class NotificationService:
    """Handles WhatsApp and SMS notifications for the hotel chatbot."""

    def __init__(self):
        self.account_sid = os.environ.get("TWILIO_ACCOUNT_SID")
        self.auth_token = os.environ.get("TWILIO_AUTH_TOKEN")
        self.from_whatsapp = os.environ.get("TWILIO_WHATSAPP_FROM")
        self.from_sms = os.environ.get("TWILIO_SMS_FROM")
        self.hotel_phone = os.environ.get("HOTEL_PHONE", "+254 708 101 604")
        self.enabled = bool(self.account_sid and self.auth_token)

        if self.enabled:
            try:
                from twilio.rest import Client

                self.client = Client(self.account_sid, self.auth_token)
                logger.info("Twilio notification service initialized")
            except ImportError:
                logger.warning("Twilio not installed. Install with: pip install twilio")
                self.enabled = False
                self.client = None
        else:
            self.client = None
            logger.info("Twilio credentials not configured. Notifications disabled.")

    def send_booking_confirmation(
        self, guest_name, phone, check_in, check_out, room_type
    ):
        """Send booking confirmation via WhatsApp/SMS."""
        message = (
            f"KARIBU! Booking Confirmed for {guest_name}\n\n"
            f"Room: {room_type}\n"
            f"Check-in: {check_in}\n"
            f"Check-out: {check_out}\n\n"
            f"Contact: {self.hotel_phone}\n"
            f"We look forward to hosting you!"
        )
        return self._send_notification(phone, message)

    def send_escalation_alert(self, guest_name, phone, issue_summary):
        """Send escalation alert to hotel management."""
        message = (
            f"ESCALATION ALERT\n\n"
            f"Guest: {guest_name}\n"
            f"Phone: {phone}\n"
            f"Issue: {issue_summary}\n"
            f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
            f"Please respond immediately."
        )
        # Send to hotel management
        return self._send_notification(self.hotel_phone, message)

    def send_concierge_notification(self, guest_name, phone, request_type, details):
        """Send concierge request notification."""
        message = (
            f"CONCIERGE REQUEST\n\n"
            f"Guest: {guest_name}\n"
            f"Request Type: {request_type}\n"
            f"Details: {details}\n"
            f"Phone: {phone}\n"
            f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        )
        return self._send_notification(self.hotel_phone, message)

    def send_safari_booking(self, guest_name, phone, safari_package, date, guests):
        """Send safari booking notification."""
        message = (
            f"SAFARI BOOKING REQUEST\n\n"
            f"Guest: {guest_name}\n"
            f"Package: {safari_package}\n"
            f"Date: {date}\n"
            f"Guests: {guests}\n\n"
            f"Our tours desk will contact you shortly."
        )
        return self._send_notification(phone, message)

    def _send_notification(self, to_phone, message):
        """Send notification via WhatsApp (preferred) or SMS."""
        if not self.enabled:
            logger.info(
                f"Notifications disabled. Would send to {to_phone}: {message[:50]}..."
            )
            return {"status": "disabled", "message": "Notifications not configured"}

        results = {"whatsapp": None, "sms": None}

        # Try WhatsApp first
        if self.from_whatsapp:
            try:
                whatsapp_message = self.client.messages.create(
                    body=message,
                    from_=self.from_whatsapp,
                    to=(
                        f"whatsapp:{to_phone}"
                        if not to_phone.startswith("whatsapp:")
                        else to_phone
                    ),
                )
                results["whatsapp"] = {
                    "sid": whatsapp_message.sid,
                    "status": whatsapp_message.status,
                }
                logger.info(f"WhatsApp sent to {to_phone}")
            except Exception as e:
                logger.error(f"WhatsApp failed: {str(e)}")
                results["whatsapp"] = {"error": str(e)}

        # Fallback to SMS
        if self.from_sms:
            try:
                sms_message = self.client.messages.create(
                    body=message, from_=self.from_sms, to=to_phone
                )
                results["sms"] = {"sid": sms_message.sid, "status": sms_message.status}
                logger.info(f"SMS sent to {to_phone}")
            except Exception as e:
                logger.error(f"SMS failed: {str(e)}")
                results["sms"] = {"error": str(e)}

        return results


# Global instance
notification_service = NotificationService()


def get_notification_service():
    """Get the notification service instance."""
    return notification_service
