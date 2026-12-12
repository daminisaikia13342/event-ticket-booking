
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.booking import Booking
from app.models.event import Event
from app.models.user import User
from app.schemas.bookings import BookingResponse
from app.api.dependencies import get_current_user


router = APIRouter(
    prefix="/api/bookings",
    tags=["Bookings"]
)


@router.get("/me", response_model=list[BookingResponse])
def get_my_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    bookings = (
        db.query(Booking)
        .filter(Booking.user_id == current_user.id)
        .order_by(Booking.booked_at.desc())
        .all()
    )

    return bookings


@router.post(
    "/{booking_id}/cancel",
    response_model=BookingResponse
)
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    booking = (
        db.query(Booking)
        .filter(Booking.id == booking_id)
        .first()
    )

    if booking is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found"
        )

    if booking.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only cancel your own bookings"
        )

    if booking.status == "cancelled":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Booking has already been cancelled"
        )

    event = (
        db.query(Event)
        .filter(Event.id == booking.event_id)
        .first()
    )

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated event not found"
        )

    now = datetime.now(timezone.utc)
    event_date = event.event_date

    if event_date.tzinfo is None:
        event_date = event_date.replace(tzinfo=timezone.utc)

    if event_date <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot cancel booking after the event has already started"
        )

    try:
        cancellation = db.execute(
            update(Booking)
            .where(
                Booking.id == booking_id,
                Booking.user_id == current_user.id,
                Booking.status == "confirmed"
            )
            .values(status="cancelled")
            .execution_options(synchronize_session=False)
        )

        if cancellation.rowcount != 1:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Booking has already been cancelled"
            )

        db.execute(
            update(Event)
            .where(Event.id == booking.event_id)
            .values(
                available_seats=Event.available_seats + booking.quantity
            )
            .execution_options(synchronize_session=False)
        )

        db.commit()

        db.refresh(booking)

        return booking

    except Exception:
        db.rollback()
        raise
