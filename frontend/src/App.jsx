
import { useEffect, useMemo, useState } from 'react'
import api from './services/api'
import AuthModal from './Components/AuthModal'
import AdminDashboard from './Components/AdminDashboard'

const categories = [
  'All Events',
  'Technology',
  'Music',
  'Business',
  'Sports',
]

const categoryImages = {
  Technology:
    'https://images.unsplash.com/photo-1540575467063-178a50c2df87?w=900',
  Music:
    'https://images.unsplash.com/photo-1501386761578-eac5c94b800a?w=900',
  Business:
    'https://images.unsplash.com/photo-1511795409834-ef04bbd61622?w=900',
  Sports:
    'https://images.unsplash.com/photo-1452626038306-9aae5e071dd3?w=900',
}

function App() {
  const [events, setEvents] = useState([])
  const [bookings, setBookings] = useState([])

  const [loading, setLoading] = useState(true)
  const [bookingLoading, setBookingLoading] = useState(false)

  const [error, setError] = useState('')
  const [bookingError, setBookingError] = useState('')
  const [message, setMessage] = useState('')

  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('All Events')
  const [activePage, setActivePage] = useState('Explore')

  const [authMode, setAuthMode] = useState(null)

  const [isAuthenticated, setIsAuthenticated] = useState(
    Boolean(localStorage.getItem('access_token'))
  )
  const [isAdmin, setIsAdmin] = useState(false)

  const fetchEvents = async () => {
    try {
      setLoading(true)
      setError('')

      const response = await api.get('/events/')
      setEvents(response.data)
    } catch (err) {
      console.error('Error fetching events:', err)

      setError(
        err.response?.data?.detail ||
          'Unable to load events. Please check the backend server.'
      )
    } finally {
      setLoading(false)
    }
  }

  const fetchBookings = async () => {
    try {
      setBookingLoading(true)
      setBookingError('')

      const response = await api.get('/bookings/me')
      setBookings(response.data)
    } catch (err) {
      console.error('Error fetching bookings:', err)

      setBookingError(
        err.response?.data?.detail ||
          'Unable to load your bookings.'
      )
    } finally {
      setBookingLoading(false)
    }
  }

  const fetchProfile = async () => {
    const token = localStorage.getItem('access_token')

    if (!token) {
      setIsAuthenticated(false)
      setIsAdmin(false)
      return
    }

    try {
      const response = await api.get('/auth/me')

      setIsAuthenticated(true)
      setIsAdmin(response.data.is_admin === true)
    } catch (err) {
      console.error('Error verifying user:', err)

      localStorage.removeItem('access_token')
      setIsAuthenticated(false)
      setIsAdmin(false)
      setBookings([])
      setActivePage('Explore')
    }
  }

  useEffect(() => {
    fetchEvents()

    if (localStorage.getItem('access_token')) {
      fetchProfile()
    }
  }, [])

  const filteredEvents = useMemo(() => {
    return events.filter((event) => {
      const searchTerm = search.toLowerCase()

      const matchesSearch =
        event.name.toLowerCase().includes(searchTerm) ||
        event.venue.toLowerCase().includes(searchTerm) ||
        event.event_code.toLowerCase().includes(searchTerm)

      const matchesCategory =
        category === 'All Events' ||
        event.category.toLowerCase() === category.toLowerCase()

      return matchesSearch && matchesCategory
    })
  }, [events, search, category])

  const formatDate = (date) => {
    return new Date(date).toLocaleDateString('en-IN', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    })
  }

  const formatDateTime = (date) => {
    return new Date(date).toLocaleString('en-IN', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
    })
  }

  const isEventStarted = (date) => {
    return new Date(date).getTime() <= Date.now()
  }

  const handleLogin = async (token) => {
    setIsAuthenticated(Boolean(token))
    setAuthMode(null)
    setMessage('You have successfully logged in.')

    await fetchProfile()
  }

  const handleLogout = () => {
    localStorage.removeItem('access_token')

    setIsAuthenticated(false)
    setIsAdmin(false)
    setBookings([])
    setActivePage('Explore')
    setAuthMode(null)
    setMessage('You have been logged out.')
  }

  const handlePageChange = async (page) => {
    setMessage('')
    setBookingError('')

    if (page === 'My Bookings') {
      if (!isAuthenticated) {
        setAuthMode('login')
        return
      }

      setActivePage('My Bookings')
      await fetchBookings()
      return
    }

    if (page === 'Admin') {
      if (!isAuthenticated) {
        setAuthMode('login')
        return
      }

      if (!isAdmin) {
        setMessage('You do not have permission to access the Admin Dashboard.')
        setActivePage('Explore')
        return
      }

      setActivePage('Admin')
      await fetchEvents()
      return
    }

    setActivePage('Explore')
  }

  const bookEvent = async (event) => {
    if (!isAuthenticated) {
      setAuthMode('login')
      return
    }

    const quantityInput = window.prompt(
      `How many tickets would you like to book for ${event.name}?`,
      '1'
    )

    if (quantityInput === null) {
      return
    }

    const quantity = Number(quantityInput)

    if (!Number.isInteger(quantity) || quantity < 1) {
      alert('Please enter a valid ticket quantity.')
      return
    }

    if (quantity > event.available_seats) {
      alert(`Only ${event.available_seats} seats are available.`)
      return
    }

    try {
      setBookingLoading(true)
      setMessage('')

      const response = await api.post(
        `/events/${event.id}/book`,
        { quantity }
      )

      setMessage(
        `Booking successful! Booking ID: ${response.data.id}. Total: ₹${response.data.total_price}`
      )

      await fetchEvents()
    } catch (err) {
      console.error('Booking error:', err)

      alert(
        err.response?.data?.detail ||
          'Unable to complete booking. Please try again.'
      )
    } finally {
      setBookingLoading(false)
    }
  }

  const cancelBooking = async (bookingId) => {
    const confirmed = window.confirm(
      'Are you sure you want to cancel this booking?'
    )

    if (!confirmed) {
      return
    }

    try {
      setBookingLoading(true)
      setBookingError('')
      setMessage('')

      await api.post(`/bookings/${bookingId}/cancel`)

      setMessage('Your booking has been cancelled successfully.')

      await fetchBookings()
      await fetchEvents()
    } catch (err) {
      console.error('Cancellation error:', err)

      setBookingError(
        err.response?.data?.detail ||
          'Unable to cancel this booking.'
      )
    } finally {
      setBookingLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800">

      {/* Navigation */}
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">

          <div className="flex items-center gap-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 text-xl text-white">
              ✦
            </div>

            <div>
              <h1 className="text-xl font-bold tracking-tight">
                Eventora
              </h1>
              <p className="text-xs text-slate-500">
                Discover experiences
              </p>
            </div>
          </div>

          <nav className="flex items-center gap-4 md:gap-8">
            {[
              'Explore',
              'My Bookings',
              ...(isAdmin ? ['Admin'] : []),
            ].map((page) => (
              <button
                key={page}
                onClick={() => handlePageChange(page)}
                className={`whitespace-nowrap text-sm font-medium transition ${
                  activePage === page
                    ? 'text-indigo-600'
                    : 'text-slate-500 hover:text-indigo-600'
                }`}
              >
                {page}
              </button>
            ))}
          </nav>

          <div className="flex items-center gap-3">
            {isAuthenticated ? (
              <button
                onClick={handleLogout}
                className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-semibold hover:bg-slate-50"
              >
                Log out
              </button>
            ) : (
              <>
                <button
                  onClick={() => setAuthMode('login')}
                  className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-semibold hover:bg-slate-50"
                >
                  Log in
                </button>

                <button
                  onClick={() => setAuthMode('register')}
                  className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700"
                >
                  Sign up
                </button>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-10">

        {/* Notifications */}
        {message && (
          <div className="mb-6 rounded-xl border border-green-200 bg-green-50 p-4 text-sm font-medium text-green-700">
            {message}
          </div>
        )}

        {/* Explore Page */}
        {activePage === 'Explore' && (
          <>
            <section className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-indigo-950 via-indigo-800 to-violet-700 px-8 py-14 text-white md:px-14">
              <div className="relative z-10 max-w-2xl">
                <span className="rounded-full border border-white/30 bg-white/10 px-4 py-2 text-xs font-semibold uppercase tracking-widest">
                  Experiences worth remembering
                </span>

                <h2 className="mt-7 text-4xl font-extrabold leading-tight md:text-5xl">
                  Find your next
                  <span className="block text-indigo-200">
                    great experience.
                  </span>
                </h2>

                <p className="mt-5 max-w-lg text-base leading-7 text-indigo-100">
                  Explore events, discover new interests and reserve your
                  tickets in just a few clicks.
                </p>

                <button
                  onClick={() =>
                    document.getElementById('events')?.scrollIntoView({
                      behavior: 'smooth',
                    })
                  }
                  className="mt-8 rounded-xl bg-white px-6 py-3 font-bold text-indigo-800 shadow-lg transition hover:bg-indigo-50"
                >
                  Explore events →
                </button>
              </div>

              <div className="pointer-events-none absolute -right-20 -top-24 h-80 w-80 rounded-full border-[45px] border-white/10" />
              <div className="pointer-events-none absolute -bottom-36 right-32 h-80 w-80 rounded-full border-[45px] border-white/10" />
            </section>

            <section id="events" className="mt-14">
              <div className="flex flex-col justify-between gap-5 md:flex-row md:items-end">
                <div>
                  <p className="text-sm font-semibold uppercase tracking-widest text-indigo-600">
                    Discover
                  </p>

                  <h2 className="mt-2 text-3xl font-bold tracking-tight">
                    Upcoming events
                  </h2>

                  <p className="mt-2 text-slate-500">
                    Find something interesting happening near you.
                  </p>
                </div>

                <div className="w-full md:max-w-sm">
                  <input
                    type="search"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    placeholder="Search events or venues..."
                    className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
                  />
                </div>
              </div>

              <div className="mt-7 flex flex-wrap gap-2">
                {categories.map((item) => (
                  <button
                    key={item}
                    onClick={() => setCategory(item)}
                    className={`rounded-full px-5 py-2.5 text-sm font-semibold transition ${
                      category === item
                        ? 'bg-indigo-600 text-white shadow-md shadow-indigo-200'
                        : 'border border-slate-200 bg-white text-slate-600 hover:border-indigo-300 hover:text-indigo-600'
                    }`}
                  >
                    {item}
                  </button>
                ))}
              </div>

              {loading && (
                <div className="py-20 text-center">
                  <p className="text-lg font-semibold text-slate-700">
                    Loading events...
                  </p>
                  <p className="mt-2 text-sm text-slate-500">
                    Connecting to the event database.
                  </p>
                </div>
              )}

              {!loading && error && (
                <div className="mt-8 rounded-2xl border border-red-200 bg-red-50 p-6 text-center">
                  <p className="font-semibold text-red-700">
                    Unable to load events
                  </p>
                  <p className="mt-2 text-sm text-red-600">
                    {error}
                  </p>

                  <button
                    onClick={fetchEvents}
                    className="mt-4 rounded-lg bg-red-600 px-5 py-2 text-sm font-semibold text-white hover:bg-red-700"
                  >
                    Try again
                  </button>
                </div>
              )}

              {!loading && !error && (
                <>
                  <div className="mt-8 grid gap-7 sm:grid-cols-2 lg:grid-cols-4">
                    {filteredEvents.map((event) => {
                      const started = isEventStarted(event.event_date)
                      const soldOut = event.available_seats <= 0

                      return (
                        <article
                          key={event.id}
                          className="group overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition duration-300 hover:-translate-y-1 hover:shadow-xl"
                        >
                          <div className="relative h-48 overflow-hidden bg-slate-200">
                            <img
                              src={
                                categoryImages[event.category] ||
                                categoryImages.Technology
                              }
                              alt={event.name}
                              className="h-full w-full object-cover transition duration-500 group-hover:scale-105"
                            />

                            <span className="absolute left-4 top-4 rounded-full bg-white/95 px-3 py-1.5 text-xs font-bold text-indigo-700">
                              {event.category}
                            </span>
                          </div>

                          <div className="p-5">
                            <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                              {formatDate(event.event_date)}
                            </p>

                            <h3 className="mt-2 min-h-14 text-lg font-bold leading-6 text-slate-800">
                              {event.name}
                            </h3>

                            <p className="mt-2 truncate text-sm text-slate-500">
                              📍 {event.venue}
                            </p>

                            <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4">
                              <div>
                                <p className="text-xs text-slate-400">
                                  Ticket price
                                </p>
                                <p className="text-xl font-extrabold text-slate-900">
                                  ₹{event.price}
                                </p>
                              </div>

                              <span className="text-xs font-medium text-slate-500">
                                {event.available_seats} seats left
                              </span>
                            </div>

                            <button
                              onClick={() => bookEvent(event)}
                              disabled={
                                soldOut ||
                                started ||
                                bookingLoading
                              }
                              className="mt-5 w-full rounded-xl bg-indigo-600 py-3 text-sm font-bold text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                            >
                              {started
                                ? 'Event started'
                                : soldOut
                                  ? 'Sold out'
                                  : bookingLoading
                                    ? 'Processing...'
                                    : 'Book tickets'}
                            </button>
                          </div>
                        </article>
                      )
                    })}
                  </div>

                  {filteredEvents.length === 0 && (
                    <div className="mt-10 rounded-2xl border border-dashed border-slate-300 bg-white py-16 text-center">
                      <p className="text-lg font-semibold text-slate-700">
                        No events found
                      </p>
                      <p className="mt-2 text-sm text-slate-500">
                        Try another search or category.
                      </p>
                    </div>
                  )}
                </>
              )}
            </section>
          </>
        )}

        {/* My Bookings Page */}
        {activePage === 'My Bookings' && (
          <section>
            <div className="mb-8">
              <p className="text-sm font-semibold uppercase tracking-widest text-indigo-600">
                Your activity
              </p>

              <h2 className="mt-2 text-3xl font-bold">
                My Bookings
              </h2>

              <p className="mt-2 text-slate-500">
                View and manage your event reservations.
              </p>
            </div>

            {bookingLoading && (
              <p className="py-10 text-center text-slate-500">
                Loading your bookings...
              </p>
            )}

            {bookingError && (
              <div className="mb-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                {bookingError}
                <button
                  onClick={fetchBookings}
                  className="ml-3 font-bold underline"
                >
                  Retry
                </button>
              </div>
            )}

            {!bookingLoading &&
              !bookingError &&
              bookings.length === 0 && (
                <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center">
                  <h3 className="text-xl font-bold text-slate-700">
                    No bookings yet
                  </h3>

                  <p className="mt-2 text-sm text-slate-500">
                    Explore upcoming events and book your first tickets.
                  </p>

                  <button
                    onClick={() => handlePageChange('Explore')}
                    className="mt-6 rounded-xl bg-indigo-600 px-6 py-3 text-sm font-bold text-white hover:bg-indigo-700"
                  >
                    Explore events
                  </button>
                </div>
              )}

            {!bookingLoading && bookings.length > 0 && (
              <div className="grid gap-5 md:grid-cols-2">
                {bookings.map((booking) => {
                  const event = events.find(
                    (item) => item.id === booking.event_id
                  )

                  const eventStarted = event
                    ? isEventStarted(event.event_date)
                    : false

                  return (
                    <article
                      key={booking.id}
                      className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
                    >
                      <div className="flex items-start justify-between gap-4">
                        <div>
                          <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                            Booking #{booking.id}
                          </p>

                          <h3 className="mt-2 text-lg font-bold text-slate-800">
                            {event?.name || `Event #${booking.event_id}`}
                          </h3>

                          {event && (
                            <p className="mt-1 text-sm text-slate-500">
                              📍 {event.venue}
                            </p>
                          )}
                        </div>

                        <span
                          className={`rounded-full px-3 py-1 text-xs font-bold ${
                            booking.status === 'confirmed'
                              ? 'bg-green-100 text-green-700'
                              : 'bg-slate-100 text-slate-600'
                          }`}
                        >
                          {booking.status}
                        </span>
                      </div>

                      <div className="mt-5 grid grid-cols-2 gap-4 border-t border-slate-100 pt-5">
                        <div>
                          <p className="text-xs text-slate-400">
                            Tickets
                          </p>
                          <p className="mt-1 font-semibold">
                            {booking.quantity}
                          </p>
                        </div>

                        <div>
                          <p className="text-xs text-slate-400">
                            Total paid
                          </p>
                          <p className="mt-1 font-semibold">
                            ₹{booking.total_price}
                          </p>
                        </div>

                        <div>
                          <p className="text-xs text-slate-400">
                            Booked on
                          </p>
                          <p className="mt-1 text-sm font-medium">
                            {formatDateTime(booking.booked_at)}
                          </p>
                        </div>

                        {event && (
                          <div>
                            <p className="text-xs text-slate-400">
                              Event date
                            </p>
                            <p className="mt-1 text-sm font-medium">
                              {formatDateTime(event.event_date)}
                            </p>
                          </div>
                        )}
                      </div>

                      {booking.status === 'confirmed' && (
                        <button
                          onClick={() => cancelBooking(booking.id)}
                          disabled={bookingLoading || eventStarted}
                          className="mt-5 w-full rounded-xl border border-red-200 py-3 text-sm font-bold text-red-600 transition hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          {eventStarted
                            ? 'Cancellation unavailable'
                            : 'Cancel booking'}
                        </button>
                      )}
                    </article>
                  )
                })}
              </div>
            )}

            <button
              onClick={() => handlePageChange('Explore')}
              className="mt-8 rounded-xl border border-slate-200 bg-white px-5 py-3 text-sm font-semibold text-slate-600 hover:bg-slate-50"
            >
              ← Back to Explore
            </button>
          </section>
        )}

        {/* Admin Dashboard Page */}
        {activePage === 'Admin' && isAdmin && (
          <AdminDashboard
            events={events}
            onRefresh={fetchEvents}
            setMessage={setMessage}
          />
        )}
      </main>

      <footer className="mt-16 border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col justify-between gap-3 px-6 py-8 text-sm text-slate-500 md:flex-row">
          <p>© 2026 Eventora. All rights reserved.</p>
          <p>Discover. Book. Experience.</p>
        </div>
      </footer>

      {authMode && (
        <AuthModal
          mode={authMode}
          onClose={() => setAuthMode(null)}
          onLogin={handleLogin}
          onSwitchMode={setAuthMode}
        />
      )}
    </div>
  )
}

export default App
