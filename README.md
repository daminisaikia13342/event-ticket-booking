# Event Ticket Booking System

A full-stack Event Ticket Booking System built as part of the Incubyte Software Craftsperson Apprentice assessment.

The application allows users to explore events, book tickets, view their bookings, and cancel reservations. Administrators can manage events, update ticket availability, and control event information.

## Features

### User Features
- User registration and login.
- JWT-based authentication.
- Browse upcoming events.
- Search events and filter by category.
- Book event tickets.
- View personal booking history.
- Cancel bookings before the event starts.
- Automatic seat restoration after cancellation.

### Admin Features
- Secure admin authentication and authorization.
- Create new events.
- View and manage events.
- Edit event details.
- Delete events.
- Add available seats to existing events.

### Booking Rules
- Event codes must be unique.
- Booking quantity must be at least one.
- Users cannot book more tickets than available seats.
- Past events cannot be booked.
- Booking records preserve the ticket price at booking time.
- Only the booking owner can cancel their booking.
- Cancelled bookings cannot be cancelled again.
- Seats are restored after successful cancellation.

## Technology Stack

### Backend
- Python
- FastAPI
- SQLAlchemy
- SQLite
- Pydantic
- JWT Authentication
- Argon2 Password Hashing

### Frontend
- React
- Vite
- JavaScript
- Tailwind CSS
- Axios

### Testing
- Pytest
- HTTPX
- Pytest-Cov

## Project Structure

```text
event-ticket-booking/
├── backend/
│   ├── app/
│   ├── tests/
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
├── prompts/
├── screenshots/
├── reports/
├── .gitignore
└── README.md
```

## Prerequisites

- Python 3.13 or compatible version
- Node.js and npm
- Git

## Setup and Installation

### 1. Clone the repository

```bash
git clone https://github.com/daminisaikia13342/event-ticket-booking.git
cd event-ticket-booking
```

### 2. Backend Setup

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment.

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the backend directory:

```env
SECRET_KEY=replace_with_a_secure_random_secret
```

Start the backend:

```bash
uvicorn app.main:app --reload
```

Backend API:

`http://127.0.0.1:8000`

Swagger API documentation:

`http://127.0.0.1:8000/docs`

### 3. Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend application:

`http://localhost:5173`

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Register a user |
| POST | `/api/auth/login` | Login |
| GET | `/api/auth/me` | Get current user profile |

### Events

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/events/` | List and search events |
| POST | `/api/events/` | Create an event (Admin) |
| PUT | `/api/events/{event_id}` | Update an event (Admin) |
| DELETE | `/api/events/{event_id}` | Delete an event (Admin) |
| POST | `/api/events/{event_id}/book` | Book tickets |
| POST | `/api/events/{event_id}/add-seats` | Add seats (Admin) |

### Bookings

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/bookings/me` | View personal bookings |
| POST | `/api/bookings/{booking_id}/cancel` | Cancel a booking |

## Testing

Backend automated tests were executed using:

```bash
pytest --cov=app --cov-report=term-missing
```

**Latest recorded test results:**
- 37 tests passed.
- 93% overall code coverage.

## Screenshots

Application screenshots are available in the `screenshots/` directory.

## My AI Usage

AI tools were used as development assistance during this assessment.

AI assistance included:
- Understanding requirements and planning implementation.
- Discussing application architecture and API design.
- Debugging errors and interpreting test failures.
- Reviewing code and improving implementation.
- Assisting with documentation and testing workflows.

I reviewed, tested, and integrated the generated suggestions into the application. I used the AI as a development assistant while remaining responsible for understanding the implementation and verifying the final functionality.

AI chat histories are maintained in the `prompts/` directory as required by the assessment instructions.

## Security Notes

- Passwords are hashed before storage.
- Protected endpoints require JWT authentication.
- Administrative operations require admin privileges.
- Secret keys and environment variables are excluded from version control.
- Never commit real credentials or `.env` files.

## Author

Damini Saikia

## License

Developed for the Incubyte Software Craftsperson Apprentice assessment.