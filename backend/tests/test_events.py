
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.database import Base, get_db
from app.models.user import User
from app.models.event import Event
from app.services.auth_service import hash_password, create_access_token


@pytest.fixture
def test_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    client = TestClient(app)

    yield client, db

    client.close()
    db.close()
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def create_admin(db):
    admin = User(
        name="Admin User",
        email="admin@example.com",
        hashed_password=hash_password("adminpassword"),
        is_admin=True
    )

    db.add(admin)
    db.commit()
    db.refresh(admin)

    return admin


def create_normal_user(client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Normal User",
            "email": "user@example.com",
            "password": "userpassword123"
        }
    )

    assert response.status_code == 201

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "user@example.com",
            "password": "userpassword123"
        }
    )

    assert login_response.status_code == 200

    return login_response.json()["access_token"]


def create_test_event(
    client,
    admin,
    event_code="TEST001",
    name="Test Event",
    venue="Test Venue",
    category="Technology",
    price=500.0,
    available_seats=100,
    event_date=None
):
    if event_date is None:
        event_date = datetime.now(timezone.utc) + timedelta(days=30)

    admin_token = create_access_token(
        data={"sub": str(admin.id)}
    )

    response = client.post(
        "/api/events/",
        headers={
            "Authorization": f"Bearer {admin_token}"
        },
        json={
            "event_code": event_code,
            "name": name,
            "venue": venue,
            "category": category,
            "event_date": event_date.isoformat(),
            "price": price,
            "available_seats": available_seats
        }
    )

    assert response.status_code == 201

    return response.json()


# --------------------------------------------------
# EVENT LIST TESTS
# --------------------------------------------------

def test_event_list_endpoint_exists(test_client):
    client, db = test_client

    response = client.get("/api/events/")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


# --------------------------------------------------
# EVENT CREATION TESTS
# --------------------------------------------------

def test_create_event_without_login(test_client):
    client, db = test_client

    response = client.post(
        "/api/events/",
        json={
            "event_code": "EVT001",
            "name": "Test Event",
            "venue": "Test Venue",
            "category": "Technology",
            "event_date": (
                datetime.now(timezone.utc) + timedelta(days=30)
            ).isoformat(),
            "price": 500,
            "available_seats": 100
        }
    )

    assert response.status_code == 401


def test_normal_user_cannot_create_event(test_client):
    client, db = test_client

    token = create_normal_user(client)

    response = client.post(
        "/api/events/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "event_code": "EVT002",
            "name": "Test Event",
            "venue": "Test Venue",
            "category": "Technology",
            "event_date": (
                datetime.now(timezone.utc) + timedelta(days=30)
            ).isoformat(),
            "price": 500,
            "available_seats": 100
        }
    )

    assert response.status_code == 403


def test_admin_can_create_event(test_client):
    client, db = test_client

    admin = create_admin(db)

    event = create_test_event(
        client,
        admin,
        event_code="EVT003"
    )

    assert event["event_code"] == "EVT003"
    assert event["name"] == "Test Event"


def test_duplicate_event_code_not_allowed(test_client):
    client, db = test_client

    admin = create_admin(db)

    create_test_event(
        client,
        admin,
        event_code="DUP001"
    )

    admin_token = create_access_token(
        data={"sub": str(admin.id)}
    )

    response = client.post(
        "/api/events/",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "event_code": "DUP001",
            "name": "Another Event",
            "venue": "Another Venue",
            "category": "Technology",
            "event_date": (
                datetime.now(timezone.utc) + timedelta(days=30)
            ).isoformat(),
            "price": 300,
            "available_seats": 50
        }
    )

    assert response.status_code == 409


# --------------------------------------------------
# EVENT UPDATE TESTS
# --------------------------------------------------

def test_admin_can_update_event(test_client):
    client, db = test_client

    admin = create_admin(db)

    event = create_test_event(
        client,
        admin,
        event_code="UPD001"
    )

    admin_token = create_access_token(
        data={"sub": str(admin.id)}
    )

    response = client.put(
        f"/api/events/{event['id']}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "event_code": "UPD001",
            "name": "Updated Event",
            "venue": "Updated Venue",
            "category": "Technology",
            "event_date": (
                datetime.now(timezone.utc) + timedelta(days=45)
            ).isoformat(),
            "price": 700,
            "available_seats": 150
        }
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Event"


# --------------------------------------------------
# EVENT DELETE TESTS
# --------------------------------------------------

def test_admin_can_delete_event(test_client):
    client, db = test_client

    admin = create_admin(db)

    event = create_test_event(
        client,
        admin,
        event_code="DEL001"
    )

    admin_token = create_access_token(
        data={"sub": str(admin.id)}
    )

    response = client.delete(
        f"/api/events/{event['id']}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 204


def test_normal_user_cannot_delete_event(test_client):
    client, db = test_client

    admin = create_admin(db)

    event = create_test_event(
        client,
        admin,
        event_code="DEL002"
    )

    user_token = create_normal_user(client)

    response = client.delete(
        f"/api/events/{event['id']}",
        headers={"Authorization": f"Bearer {user_token}"}
    )

    assert response.status_code == 403


def test_delete_event_without_login(test_client):
    client, db = test_client

    admin = create_admin(db)

    event = create_test_event(
        client,
        admin,
        event_code="DEL003"
    )

    response = client.delete(
        f"/api/events/{event['id']}"
    )

    assert response.status_code == 401


def test_delete_nonexistent_event(test_client):
    client, db = test_client

    admin = create_admin(db)

    admin_token = create_access_token(
        data={"sub": str(admin.id)}
    )

    response = client.delete(
        "/api/events/9999",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 404


# --------------------------------------------------
# EVENT SEARCH AND FILTER TESTS
# --------------------------------------------------

def test_search_events_by_name(test_client):
    client, db = test_client

    admin = create_admin(db)

    create_test_event(
        client,
        admin,
        event_code="MUSIC001",
        name="Live Music Concert",
        category="Music"
    )

    response = client.get("/api/events/?search=Music")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["event_code"] == "MUSIC001"


def test_search_events_by_event_code(test_client):
    client, db = test_client

    admin = create_admin(db)

    create_test_event(
        client,
        admin,
        event_code="TECH001",
        name="Technology Conference",
        category="Technology"
    )

    response = client.get("/api/events/?search=TECH001")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["event_code"] == "TECH001"


def test_filter_events_by_category(test_client):
    client, db = test_client

    admin = create_admin(db)

    create_test_event(
        client,
        admin,
        event_code="MUSIC002",
        name="Music Festival",
        category="Music"
    )

    create_test_event(
        client,
        admin,
        event_code="TECH002",
        name="Tech Conference",
        category="Technology"
    )

    response = client.get("/api/events/?category=Music")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["category"] == "Music"


def test_search_and_category_filter_together(test_client):
    client, db = test_client

    admin = create_admin(db)

    create_test_event(
        client,
        admin,
        event_code="MUSIC003",
        name="Classical Music Night",
        category="Music"
    )

    create_test_event(
        client,
        admin,
         event_code="ROCK004",
        name="Rock Concert",
        category="Music"
    )

    create_test_event(
        client,
        admin,
        event_code="TECH003",
        name="Music Technology Expo",
        category="Technology"
    )

    response = client.get(
        "/api/events/?search=Music&category=Music"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["event_code"] == "MUSIC003"
