
import { useState } from 'react'
import api from '../services/api'

const initialForm = {
  event_code: '',
  name: '',
  venue: '',
  category: 'Technology',
  event_date: '',
  price: '',
  available_seats: '',
}

function toLocalDateTime(value) {
  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return ''

  const offset = date.getTimezoneOffset() * 60000

  return new Date(date.getTime() - offset)
    .toISOString()
    .slice(0, 16)
}

function AdminDashboard({ events, onRefresh, setMessage }) {
  const [form, setForm] = useState(initialForm)
  const [editingEvent, setEditingEvent] = useState(null)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const updateField = (e) => {
    const { name, value } = e.target

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }))
  }

  const resetForm = () => {
    setForm(initialForm)
    setEditingEvent(null)
    setError('')
  }

  const handleSubmit = async (e) => {
    e.preventDefault()

    setError('')

    if (!form.event_date) {
      setError('Please select the event date and time.')
      return
    }

    const price = Number(form.price)
    const seats = Number(form.available_seats)

    if (!Number.isFinite(price) || price < 0) {
      setError('Please enter a valid ticket price.')
      return
    }

    if (!Number.isInteger(seats) || seats < 0) {
      setError('Available seats must be a non-negative integer.')
      return
    }

    const payload = {
      event_code: form.event_code.trim(),
      name: form.name.trim(),
      venue: form.venue.trim(),
      category: form.category.trim(),
      event_date: new Date(form.event_date).toISOString(),
      price,
      available_seats: seats,
    }

    try {
      setSaving(true)

      if (editingEvent) {
        await api.put(`/events/${editingEvent.id}`, payload)
        setMessage('Event updated successfully.')
      } else {
        await api.post('/events/', payload)
        setMessage('Event created successfully.')
      }

      resetForm()
      await onRefresh()
    } catch (err) {
      console.error('Event save error:', err)

      setError(
        err.response?.data?.detail ||
        'Unable to save the event. Please try again.'
      )
    } finally {
      setSaving(false)
    }
  }

  const startEditing = (event) => {
    setEditingEvent(event)

    setForm({
      event_code: event.event_code,
      name: event.name,
      venue: event.venue,
      category: event.category,
      event_date: toLocalDateTime(event.event_date),
      price: String(event.price),
      available_seats: String(event.available_seats),
    })

    setError('')

    window.scrollTo({
      top: 0,
      behavior: 'smooth',
    })
  }

  const deleteEvent = async (event) => {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${event.name}"?`
    )

    if (!confirmed) return

    try {
      setError('')

      await api.delete(`/events/${event.id}`)

      setMessage('Event deleted successfully.')

      if (editingEvent?.id === event.id) {
        resetForm()
      }

      await onRefresh()
    } catch (err) {
      console.error('Delete event error:', err)

      setError(
        err.response?.data?.detail ||
        'Unable to delete this event. It may have existing bookings.'
      )
    }
  }

  const addSeats = async (event) => {
    const quantityInput = window.prompt(
      `How many seats would you like to add to "${event.name}"?`,
      '10'
    )

    if (quantityInput === null) return

    const quantity = Number(quantityInput)

    if (!Number.isInteger(quantity) || quantity < 1) {
      setError('Please enter a valid positive whole number.')
      return
    }

    try {
      setError('')

      await api.post(`/events/${event.id}/add-seats`, {
        quantity,
      })

      setMessage(`${quantity} seats added successfully.`)

      await onRefresh()
    } catch (err) {
      console.error('Add seats error:', err)

      setError(
        err.response?.data?.detail ||
        'Unable to add seats. Please try again.'
      )
    }
  }

  return (
    <section>
      <div className="mb-8">
        <p className="text-sm font-semibold uppercase tracking-widest text-indigo-600">
          Administration
        </p>

        <h2 className="mt-2 text-3xl font-bold">
          Admin Dashboard
        </h2>

        <p className="mt-2 text-slate-500">
          Create, manage and update your events.
        </p>
      </div>

      {error && (
        <div className="mb-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Create or Edit Event */}
      <div className="mb-10 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h3 className="text-xl font-bold">
          {editingEvent ? 'Edit Event' : 'Create New Event'}
        </h3>

        <p className="mt-1 text-sm text-slate-500">
          Enter the event information below.
        </p>

        <form onSubmit={handleSubmit} className="mt-6">
          <div className="grid gap-5 sm:grid-cols-2">

            <div>
              <label className="mb-2 block text-sm font-semibold">
                Event Code
              </label>
              <input
                name="event_code"
                value={form.event_code}
                onChange={updateField}
                required
                minLength={2}
                maxLength={50}
                placeholder="TECH2027"
                className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-indigo-500"
              />
            </div>

            <div>
              <label className="mb-2 block text-sm font-semibold">
                Event Name
              </label>
              <input
                name="name"
                value={form.name}
                onChange={updateField}
                required
                minLength={2}
                maxLength={150}
                placeholder="Future Tech Summit"
                className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-indigo-500"
              />
            </div>

            <div>
              <label className="mb-2 block text-sm font-semibold">
                Venue
              </label>
              <input
                name="venue"
                value={form.venue}
                onChange={updateField}
                required
                minLength={2}
                maxLength={200}
                placeholder="Guwahati Convention Centre"
                className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-indigo-500"
              />
            </div>

            <div>
              <label className="mb-2 block text-sm font-semibold">
                Category
              </label>
              <select
                name="category"
                value={form.category}
                onChange={updateField}
                className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 outline-none focus:border-indigo-500"
              >
                <option>Technology</option>
                <option>Music</option>
                <option>Business</option>
                <option>Sports</option>
              </select>
            </div>

            <div>
              <label className="mb-2 block text-sm font-semibold">
                Event Date and Time
              </label>
              <input
                type="datetime-local"
                name="event_date"
                value={form.event_date}
                onChange={updateField}
                required
                className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-indigo-500"
              />
            </div>

            <div>
              <label className="mb-2 block text-sm font-semibold">
                Ticket Price (₹)
              </label>
              <input
                type="number"
                name="price"
                value={form.price}
                onChange={updateField}
                required
                min="0"
                step="0.01"
                placeholder="499"
                className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-indigo-500"
              />
            </div>

            <div>
              <label className="mb-2 block text-sm font-semibold">
                Available Seats
              </label>
              <input
                type="number"
                name="available_seats"
                value={form.available_seats}
                onChange={updateField}
                required
                min="0"
                step="1"
                placeholder="100"
                className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-indigo-500"
              />
            </div>
          </div>

          <div className="mt-6 flex flex-wrap gap-3">
            <button
              type="submit"
              disabled={saving}
              className="rounded-xl bg-indigo-600 px-6 py-3 text-sm font-bold text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              {saving
                ? 'Saving...'
                : editingEvent
                  ? 'Update Event'
                  : 'Create Event'}
            </button>

            {editingEvent && (
              <button
                type="button"
                onClick={resetForm}
                className="rounded-xl border border-slate-200 px-6 py-3 text-sm font-semibold hover:bg-slate-50"
              >
                Cancel Edit
              </button>
            )}
          </div>
        </form>
      </div>

      {/* Existing Events */}
      <div>
        <div className="mb-5 flex items-center justify-between gap-4">
          <div>
            <h3 className="text-xl font-bold">
              Manage Events
            </h3>
            <p className="mt-1 text-sm text-slate-500">
              {events.length} events in the system
            </p>
          </div>

          <button
            onClick={onRefresh}
            className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-semibold hover:bg-white"
          >
            Refresh
          </button>
        </div>

        {events.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-white py-12 text-center text-slate-500">
            No events available. Create your first event above.
          </div>
        ) : (
          <div className="grid gap-5 md:grid-cols-2">
            {events.map((event) => (
              <article
                key={event.id}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-bold text-indigo-700">
                      {event.category}
                    </span>

                    <h4 className="mt-3 text-lg font-bold">
                      {event.name}
                    </h4>

                    <p className="mt-1 text-sm text-slate-500">
                      {event.event_code} · {event.venue}
                    </p>
                  </div>

                  <span className="whitespace-nowrap text-sm font-bold">
                    ₹{event.price}
                  </span>
                </div>

                <div className="mt-4 flex justify-between border-t border-slate-100 pt-4 text-sm">
                  <span className="text-slate-500">
                    Available seats
                  </span>
                  <strong>{event.available_seats}</strong>
                </div>

                <p className="mt-2 text-xs text-slate-500">
                  {new Date(event.event_date).toLocaleString('en-IN')}
                </p>

                <div className="mt-5 flex flex-wrap gap-2">
                  <button
                    onClick={() => startEditing(event)}
                    className="rounded-lg bg-indigo-50 px-4 py-2 text-sm font-semibold text-indigo-700 hover:bg-indigo-100"
                  >
                    Edit
                  </button>

                  <button
                    onClick={() => addSeats(event)}
                    className="rounded-lg bg-green-50 px-4 py-2 text-sm font-semibold text-green-700 hover:bg-green-100"
                  >
                    Add Seats
                  </button>

                  <button
                    onClick={() => deleteEvent(event)}
                    className="rounded-lg bg-red-50 px-4 py-2 text-sm font-semibold text-red-600 hover:bg-red-100"
                  >
                    Delete
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </section>
  )
}

export default AdminDashboard
