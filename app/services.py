from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import Booking, BookingStatus, RoomType


def date_range_overlaps(start_a: date, end_a: date, start_b: date, end_b: date) -> bool:
    return start_a < end_b and end_a > start_b


def get_booked_rooms_for_period(
    db: Session, room_type_id: int, check_in: date, check_out: date
) -> int:
    stmt = select(func.coalesce(func.sum(Booking.rooms_booked), 0)).where(
        Booking.room_type_id == room_type_id,
        Booking.status == BookingStatus.CONFIRMED,
        Booking.check_in < check_out,
        Booking.check_out > check_in,
    )
    return int(db.scalar(stmt) or 0)


def get_availability(db: Session, room_type_id: int, check_in: date, check_out: date) -> dict:
    room_type = db.get(RoomType, room_type_id)
    if room_type is None:
        raise ValueError("Room type not found")

    booked = get_booked_rooms_for_period(db, room_type_id, check_in, check_out)
    available = room_type.total_rooms - booked
    return {
        "room_type_id": room_type_id,
        "check_in": check_in,
        "check_out": check_out,
        "total_rooms": room_type.total_rooms,
        "booked_rooms": booked,
        "available_rooms": max(available, 0),
    }
