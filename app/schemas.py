from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from .models import BookingStatus


class HotelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    city: str = Field(min_length=1, max_length=120)


class HotelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    city: str
    created_at: datetime


class RoomTypeCreate(BaseModel):
    hotel_id: int
    name: str = Field(min_length=1, max_length=80)
    price_per_night: Decimal = Field(gt=0)
    total_rooms: int = Field(gt=0)


class RoomTypeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    hotel_id: int
    name: str
    price_per_night: Decimal
    total_rooms: int
    created_at: datetime


class AvailabilityOut(BaseModel):
    room_type_id: int
    check_in: date
    check_out: date
    total_rooms: int
    booked_rooms: int
    available_rooms: int


class BookingCreate(BaseModel):
    room_type_id: int
    guest_name: str = Field(min_length=1, max_length=120)
    check_in: date
    check_out: date
    rooms_booked: int = Field(gt=0)


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_type_id: int
    guest_name: str
    check_in: date
    check_out: date
    rooms_booked: int
    status: BookingStatus
    created_at: datetime
