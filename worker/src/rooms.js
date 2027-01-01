/**
 * Room catalogue, availability and reservation management.
 * Author: Cavin Otieno
 *
 * Port of scripts/booking.py so the edge deployment accepts the same
 * reservations as the Flask deployment.
 */

export const ROOMS = {
  standard: {
    name: "Standard Room",
    description:
      "Comfortable room with city views, king bed, work desk, and en-suite bathroom.",
    price_per_night: 150,
    amenities: ["King Bed", "City View", "Free WiFi", "Mini Bar", "Work Desk"],
    max_guests: 2,
  },
  deluxe: {
    name: "Deluxe Room",
    description:
      "Spacious room with panoramic views, king bed, sitting area, and luxury bathroom.",
    price_per_night: 250,
    amenities: [
      "King Bed",
      "Panoramic View",
      "Free WiFi",
      "Mini Bar",
      "Sitting Area",
      "Bathtub",
    ],
    max_guests: 2,
  },
  suite: {
    name: "Executive Suite",
    description:
      "Luxurious suite with separate living area, bedroom, and premium amenities.",
    price_per_night: 450,
    amenities: [
      "King Bed",
      "Living Room",
      "Panoramic View",
      "Free WiFi",
      "Premium Mini Bar",
      "Jacuzzi",
      "Butler Service",
    ],
    max_guests: 4,
  },
  family: {
    name: "Family Room",
    description:
      "Large room perfect for families with connecting rooms and kids' amenities.",
    price_per_night: 350,
    amenities: [
      "Two Beds",
      "Connecting Room Option",
      "Kids Corner",
      "Free WiFi",
      "Mini Bar",
    ],
    max_guests: 6,
  },
};

/** Number of rooms of each type held in inventory. */
const INVENTORY_PER_TYPE = 5;

const REQUIRED_FIELDS = [
  "guest_name",
  "email",
  "phone",
  "check_in",
  "check_out",
  "room_type",
];

function parseDate(value) {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(value || ""));
  if (!match) {
    return null;
  }
  const date = new Date(
    Number(match[1]),
    Number(match[2]) - 1,
    Number(match[3]),
    0,
    0,
    0,
    0
  );
  if (Number.isNaN(date.getTime())) {
    return null;
  }
  return date;
}

function confirmationCode() {
  const alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  let code = "";
  for (let i = 0; i < 6; i += 1) {
    code += alphabet[Math.floor(Math.random() * alphabet.length)];
  }
  return code;
}

function bookingId() {
  const stamp = new Date()
    .toISOString()
    .replace(/[-:T.Z]/g, "")
    .slice(0, 14);
  const suffix = Math.random().toString(36).slice(2, 6).toUpperCase();
  return `BK${stamp}${suffix}`;
}

/** Check room availability for the given date range. */
export function checkAvailability(bookings, checkIn, checkOut, roomType = null) {
  const checkInDate = parseDate(checkIn);
  const checkOutDate = parseDate(checkOut);

  if (!checkInDate || !checkOutDate) {
    return { available: false, error: "Invalid date format. Use YYYY-MM-DD" };
  }

  const now = new Date();
  now.setHours(0, 0, 0, 0);
  if (checkInDate < now) {
    return { available: false, error: "Check-in date cannot be in the past" };
  }
  if (checkOutDate <= checkInDate) {
    return { available: false, error: "Check-out must be after check-in" };
  }

  const nights = Math.round((checkOutDate - checkInDate) / 86400000);

  const overlapping = bookings
    .filter((booking) => booking.status === "confirmed")
    .filter((booking) => {
      const bookedIn = parseDate(booking.check_in);
      const bookedOut = parseDate(booking.check_out);
      if (!bookedIn || !bookedOut) {
        return false;
      }
      return !(checkOutDate <= bookedIn || checkInDate >= bookedOut);
    })
    .map((booking) => booking.room_type);

  const availableRooms = [];
  for (const [key, room] of Object.entries(ROOMS)) {
    if (roomType && key !== roomType) {
      continue;
    }
    const bookedCount = overlapping.filter((type) => type === key).length;
    if (bookedCount < INVENTORY_PER_TYPE) {
      availableRooms.push({
        type: key,
        name: room.name,
        price_per_night: room.price_per_night,
        estimated_total: room.price_per_night * nights,
        available_units: INVENTORY_PER_TYPE - bookedCount,
      });
    }
  }

  return {
    available: availableRooms.length > 0,
    check_in: checkIn,
    check_out: checkOut,
    nights,
    available_rooms: availableRooms,
  };
}

/** Create a reservation. */
export function createBooking(bookings, bookingData) {
  for (const field of REQUIRED_FIELDS) {
    if (!bookingData[field]) {
      return { success: false, error: `Missing required field: ${field}` };
    }
  }

  const availability = checkAvailability(
    bookings,
    bookingData.check_in,
    bookingData.check_out,
    bookingData.room_type
  );

  if (!availability.available) {
    return { success: false, error: availability.error || "Room not available" };
  }

  const specific = availability.available_rooms.find(
    (room) => room.type === bookingData.room_type
  );
  if (!specific || specific.available_units <= 0) {
    return {
      success: false,
      error: "Selected room type is no longer available for these dates",
    };
  }

  const room = ROOMS[bookingData.room_type] || {};
  const booking = {
    id: bookingId(),
    guest_name: bookingData.guest_name,
    email: bookingData.email,
    phone: bookingData.phone,
    check_in: bookingData.check_in,
    check_out: bookingData.check_out,
    room_type: bookingData.room_type,
    room_name: room.name || "Standard Room",
    guests: Number(bookingData.guests) || 1,
    nights: availability.nights,
    price_per_night: room.price_per_night || 150,
    total_price: (room.price_per_night || 150) * availability.nights,
    status: "pending",
    special_requests: bookingData.special_requests || "",
    payment_status: "pending",
    confirmation_code: confirmationCode(),
    created_at: new Date().toISOString(),
  };

  return { success: true, booking };
}

/** Cancel a reservation after verifying the guest email. */
export function cancelBooking(booking, email) {
  if (!booking) {
    return { success: false, error: "Booking not found" };
  }
  if (booking.email !== email) {
    return { success: false, error: "Email does not match booking records" };
  }
  if (booking.status === "cancelled") {
    return { success: false, error: "Booking is already cancelled" };
  }

  booking.status = "cancelled";
  booking.cancelled_at = new Date().toISOString();
  return {
    success: true,
    message: "Booking cancelled successfully",
    booking_id: booking.id,
    confirmation_code: booking.confirmation_code,
  };
}
