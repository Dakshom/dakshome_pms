import sqlite3
import requests
from icalendar import Calendar

def fetch_ical_bookings(ical_url, source_name):
    response = requests.get(ical_url)
    ical_data = Calendar.from_ical(response.text)
    bookings = []

    for component in ical_data.walk():
        if component.name == "VEVENT":
            guest_name = component.get('SUMMARY')
            checkin_date = str(component.get('DTSTART').dt)
            checkout_date = str(component.get('DTEND').dt)
            bookings.append({
                "guest_name": guest_name,
                "checkin_date": checkin_date,
                "checkout_date": checkout_date,
                "source": source_name,
                "room_number": None,
                "paid_status": "Pending",
                "checkin_status": "Not Checked-in"
            })
    return bookings

def update_bookings_in_db(bookings):
    conn = sqlite3.connect('pms.db')
    cursor = conn.cursor()
    for booking in bookings:
        cursor.execute("""
            SELECT * FROM booking 
            WHERE guest_name=? AND checkin_date=? AND checkout_date=? AND source=?
        """, (booking['guest_name'], booking['checkin_date'], booking['checkout_date'], booking['source']))
        if not cursor.fetchone():
            cursor.execute("""
                INSERT INTO booking 
                (guest_name, checkin_date, checkout_date, source, room_number, paid_status, checkin_status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (booking['guest_name'], booking['checkin_date'], booking['checkout_date'],
                  booking['source'], booking['room_number'], booking['paid_status'], booking['checkin_status']))
            print(f"Added booking: {booking['guest_name']} from {booking['source']}")
    conn.commit()
    conn.close()

if __name__ == "__main__":
    booking_com_url = "YOUR_BOOKING_COM_ICAL_URL"
    airbnb_url = "YOUR_AIRBNB_ICAL_URL"
    all_bookings = []
    all_bookings += fetch_ical_bookings(booking_com_url, "Booking.com")
    all_bookings += fetch_ical_bookings(airbnb_url, "Airbnb")
    update_bookings_in_db(all_bookings)

