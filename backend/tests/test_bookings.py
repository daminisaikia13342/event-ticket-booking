
from datetime import datetime, timezone

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.database import Base, get_db
from app.models.user import User
from app.models.event import Event
from app.services.auth_service import create_access_token


@pytest.fixture
def test_client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine
    )

    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        yield client, db

    app.dependency_overrides.clear()
    db.close()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


def create_admin(db):
    admin = User(
        name="Admin User",
        email="booking_admin@example.com",
        hashed_password="dummy-password",
        is_admin=True
    )

    db.add(admin)
    db.commit()
    db.refresh(admin)

    return admin


def create_test_event(
    client,
    admin,
    event_code="BOOK001",
    event_date="2027-06-15T10:00:00",
    available_seats=100
):
    token = create_access_token(data={"sub": str(admin.id)})

    response = client.post(
        "/api/events/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "event_code": event_code,
            "name": "Technology Conference",
            "venue": "Guwahati",
            "category": "Technology",
            "event_date": event_date,
            "price": 500,
            "available_seats": available_seats
        }
    )

    assert response.status_code == 201

    return response.json()


def create_normal_user(
    client,
    email="booking_user@example.com"
):
    user_data = {
        "name": "Booking User",
        "email": email,
        "password": "Test@123"
    }

    register_response = client.post(
        "/api/auth/register",
        json=user_data
    )

    assert register_response.status_code == 201

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": user_data["email"],
            "password": user_data["password"]
        }
    )

    assert login_response.status_code == 200

    return login_response.json()["access_token"]


def book_tickets(client, event_id, token, quantity=2):
    return client.post(
        f"/api/events/{event_id}/book",
        headers={"Authorization": f"Bearer {token}"},
        json={"quantity": quantity}
    )


# --------------------------------------------------
# BOOKING TESTS
# --------------------------------------------------

def test_user_can_book_event_tickets(test_client):
    client, db = test_client

    admin = create_admin(db)
    event = create_test_event(client, admin)

    user_token = create_normal_user(client)

    response = book_tickets(
        client,
        event["id"],
        user_token,
        2
    )

    assert response.status_code == 201

    booking_data = response.json()

    assert booking_data["event_id"] == event["id"]
    assert booking_data["quantity"] == 2
    assert booking_data["total_price"] == 1000
    assert booking_data["status"] == "confirmed"

    updated_event = client.get("/api/events/")

    booked_event = next(
        item for item in updated_event.json()
        if item["id"] == event["id"]
    )

    assert booked_event["available_seats"] == 98


def test_booking_without_login_is_rejected(test_client):
    client, db = test_client

    admin = create_admin(db)
    event = create_test_event(client, admin)

    response = client.post(
        f"/api/events/{event['id']}/book",
        json={"quantity": 2}
    )

    assert response.status_code == 401


def test_booking_more_than_available_seats_is_rejected(test_client):
    client, db = test_client

    admin = create_admin(db)
    event = create_test_event(
        client,
        admin,
        event_code="BOOK002",
        available_seats=2
    )

    user_token = create_normal_user(client)

    response = book_tickets(
        client,
        event["id"],
        user_token,
        3
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Not enough seats available"


def test_zero_ticket_quantity_is_rejected(test_client):
    client, db = test_client

    admin = create_admin(db)
    event = create_test_event(
        client,
        admin,
        event_code="BOOK003"
    )

    user_token = create_normal_user(client)

    response = book_tickets(
        client,
        event["id"],
        user_token,
        0
    )

    assert response.status_code == 422


def test_booking_past_event_is_rejected(test_client):
    client, db = test_client

    admin = create_admin(db)
    event = create_test_event(
        client,
        admin,
        event_code="BOOK004",
        event_date="2020-01-01T10:00:00"
    )

    user_token = create_normal_user(client)

    response = book_tickets(
        client,
        event["id"],
        user_token,
        1
    )

    assert response.status_code == 400
    assert "already started" in response.json()["detail"]


def test_booking_nonexistent_event_is_rejected(test_client):
    client, db = test_client

    user_token = create_normal_user(client)

    response = book_tickets(
        client,
        999,
        user_token,
        1
    )

    assert response.status_code == 404


def test_booking_exactly_available_seats_leaves_zero(test_client):
    client, db = test_client

    admin = create_admin(db)
    event = create_test_event(
        client,
        admin,
        event_code="BOOK005",
        available_seats=2
    )

    user_token = create_normal_user(client)

    response = book_tickets(
        client,
        event["id"],
        user_token,
        2
    )

    assert response.status_code == 201

    updated_event = db.query(Event).filter(
        Event.id == event["id"]
    ).first()

    assert updated_event.available_seats == 0

    second_user_token = create_normal_user(
        client,
        "second_booking_user@example.com"
    )

    second_response = book_tickets(
        client,
        event["id"],
        second_user_token,
        1
    )

    assert second_response.status_code == 400
    assert second_response.json()["detail"] == "Not enough seats available"
    assert updated_event.available_seats == 0


# --------------------------------------------------
# BOOKING HISTORY TESTS
# --------------------------------------------------

def test_user_can_view_own_bookings(test_client):
    client, db = test_client

    admin = create_admin(db)
    event = create_test_event(client, admin)

    user_token = create_normal_user(client)

    booking_response = book_tickets(
        client,
        event["id"],
        user_token,
        2
    )

    assert booking_response.status_code == 201

    response = client.get(
        "/api/bookings/me",
        headers={"Authorization": f"Bearer {user_token}"}
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["event_id"] == event["id"]
    assert response.json()[0]["quantity"] == 2


def test_booking_history_requires_login(test_client):
    client, db = test_client

    response = client.get("/api/bookings/me")

    assert response.status_code == 401


# --------------------------------------------------
# BOOKING CANCELLATION TESTS
# --------------------------------------------------

def test_user_can_cancel_own_booking(test_client):
    client, db = test_client

    admin = create_admin(db)
    event = create_test_event(client, admin)

    user_token = create_normal_user(client)

    booking_response = book_tickets(
        client,
        event["id"],
        user_token,
        2
    )

    booking_id = booking_response.json()["id"]

    response = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {user_token}"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"

    updated_events = client.get("/api/events/").json()

    updated_event = next(
        item for item in updated_events
        if item["id"] == event["id"]
    )

    assert updated_event["available_seats"] == 100


def test_user_cannot_cancel_another_users_booking(test_client):
    client, db = test_client

    admin = create_admin(db)
    event = create_test_event(client, admin)

    first_user_token = create_normal_user(
        client,
        "first_user@example.com"
    )

    second_user_token = create_normal_user(
        client,
        "second_user@example.com"
    )

    booking_response = book_tickets(
        client,
        event["id"],
        first_user_token,
        2
    )

    booking_id = booking_response.json()["id"]

    response = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {second_user_token}"}
    )

    assert response.status_code == 403


def test_booking_cannot_be_cancelled_twice(test_client):
    client, db = test_client

    admin = create_admin(db)
    event = create_test_event(client, admin)

    user_token = create_normal_user(client)

    booking_response = book_tickets(
        client,
        event["id"],
        user_token,
        2
    )

    booking_id = booking_response.json()["id"]

    first_response = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {user_token}"}
    )

    assert first_response.status_code == 200

    second_response = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {user_token}"}
    )

    assert second_response.status_code == 400


def test_booking_cannot_be_cancelled_after_event_starts(test_client):
    client, db = test_client

    admin = create_admin(db)
    event = create_test_event(client, admin)

    user_token = create_normal_user(client)

    booking_response = book_tickets(
        client,
        event["id"],
        user_token,
        2
    )

    booking_id = booking_response.json()["id"]

    event_record = db.query(Event).filter(
        Event.id == event["id"]
    ).first()

    event_record.event_date = datetime(2020, 1, 1, 10, 0)
    db.commit()

    response = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {user_token}"}
    )

    assert response.status_code == 400
    assert "already started" in response.json()["detail"]


def test_nonexistent_booking_cannot_be_cancelled(test_client):
    client, db = test_client

    user_token = create_normal_user(client)

    response = client.post(
        "/api/bookings/999/cancel",
        headers={"Authorization": f"Bearer {user_token}"}
    )

    assert response.status_code == 404


# --------------------------------------------------
# ADMIN ADD-SEATS TESTS
# --------------------------------------------------

def test_admin_can_add_seats_to_event(test_client):
    client, db = test_client

    admin = create_admin(db)
    event = create_test_event(
        client,
        admin,
        event_code="SEAT001",
        available_seats=50
    )

    admin_token = create_access_token(
        data={"sub": str(admin.id)}
    )

    response = client.post(
        f"/api/events/{event['id']}/add-seats",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"quantity": 20}
    )

    assert response.status_code == 200
    assert response.json()["available_seats"] == 70


def test_normal_user_cannot_add_seats(test_client):
    client, db = test_client

    admin = create_admin(db)
    event = create_test_event(
        client,
        admin,
        event_code="SEAT002"
    )

    user_token = create_normal_user(client)

    response = client.post(
        f"/api/events/{event['id']}/add-seats",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"quantity": 20}
    )

    assert response.status_code == 403


def test_adding_seats_requires_login(test_client):
    client, db = test_client

    admin = create_admin(db)
    event = create_test_event(
        client,
        admin,
        event_code="SEAT003"
    )

    response = client.post(
        f"/api/events/{event['id']}/add-seats",
        json={"quantity": 20}
    )

    assert response.status_code == 401


def test_adding_zero_seats_is_rejected(test_client):
    client, db = test_client

    admin = create_admin(db)
    event = create_test_event(
        client,
        admin,
        event_code="SEAT004"
    )

    admin_token = create_access_token(
        data={"sub": str(admin.id)}
    )

    response = client.post(
        f"/api/events/{event['id']}/add-seats",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"quantity": 0}
    )

    assert response.status_code == 422
