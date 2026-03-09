from datetime import date
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .database import get_db, init_db
from .models import Booking, BookingStatus, Hotel, RoomType
from .schemas import (
    AvailabilityOut,
    BookingCreate,
    BookingOut,
    HotelCreate,
    HotelOut,
    RoomTypeCreate,
    RoomTypeOut,
)
from .services import get_availability

app = FastAPI(title="Hotel Booking Engine", version="0.1.0")
STATIC_DIR = Path(__file__).resolve().parent / "static"
INDEX_FILE = STATIC_DIR / "index.html"


@app.on_event("startup")
def startup_event() -> None:
    init_db()


def validate_date_range(check_in: date, check_out: date) -> None:
    if check_out <= check_in:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="check_out must be after check_in",
        )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(INDEX_FILE)


@app.post("/hotels", response_model=HotelOut, status_code=status.HTTP_201_CREATED)
def create_hotel(payload: HotelCreate, db: Session = Depends(get_db)) -> Hotel:
    hotel = Hotel(name=payload.name.strip(), city=payload.city.strip())
    db.add(hotel)
    db.commit()
    db.refresh(hotel)
    return hotel


@app.get("/hotels", response_model=list[HotelOut])
def list_hotels(db: Session = Depends(get_db)) -> list[Hotel]:
    return db.query(Hotel).order_by(Hotel.id.asc()).all()


@app.post("/room-types", response_model=RoomTypeOut, status_code=status.HTTP_201_CREATED)
def create_room_type(payload: RoomTypeCreate, db: Session = Depends(get_db)) -> RoomType:
    hotel = db.get(Hotel, payload.hotel_id)
    if hotel is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hotel not found")

    room_type = RoomType(
        hotel_id=payload.hotel_id,
        name=payload.name.strip(),
        price_per_night=payload.price_per_night,
        total_rooms=payload.total_rooms,
    )
    db.add(room_type)
    db.commit()
    db.refresh(room_type)
    return room_type


@app.get("/room-types", response_model=list[RoomTypeOut])
def list_room_types(
    hotel_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
) -> list[RoomType]:
    query = db.query(RoomType).order_by(RoomType.id.asc())
    if hotel_id is not None:
        query = query.filter(RoomType.hotel_id == hotel_id)
    return query.all()


@app.get("/availability", response_model=AvailabilityOut)
def check_availability(
    room_type_id: int = Query(gt=0),
    check_in: date = Query(),
    check_out: date = Query(),
    db: Session = Depends(get_db),
) -> dict:
    validate_date_range(check_in, check_out)
    try:
        return get_availability(db, room_type_id, check_in, check_out)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@app.post("/bookings", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(payload: BookingCreate, db: Session = Depends(get_db)) -> Booking:
    validate_date_range(payload.check_in, payload.check_out)

    room_type = db.get(RoomType, payload.room_type_id)
    if room_type is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Room type not found")

    availability = get_availability(db, payload.room_type_id, payload.check_in, payload.check_out)
    if payload.rooms_booked > availability["available_rooms"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Insufficient availability. "
                f"requested={payload.rooms_booked}, available={availability['available_rooms']}"
            ),
        )

    booking = Booking(
        room_type_id=payload.room_type_id,
        guest_name=payload.guest_name.strip(),
        check_in=payload.check_in,
        check_out=payload.check_out,
        rooms_booked=payload.rooms_booked,
        status=BookingStatus.CONFIRMED,
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking


@app.get("/bookings", response_model=list[BookingOut])
def list_bookings(
    room_type_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
) -> list[Booking]:
    query = db.query(Booking).order_by(Booking.id.desc())
    if room_type_id is not None:
        query = query.filter(Booking.room_type_id == room_type_id)
    return query.all()


@app.get("/bookings/{booking_id}", response_model=BookingOut)
def get_booking(booking_id: int, db: Session = Depends(get_db)) -> Booking:
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
    return booking


@app.post("/bookings/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(booking_id: int, db: Session = Depends(get_db)) -> Booking:
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
    if booking.status == BookingStatus.CANCELLED:
        return booking

    booking.status = BookingStatus.CANCELLED
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking
