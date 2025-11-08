import os
from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
import qrcode

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///pms.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    guest_name = db.Column(db.String(100))
    checkin_date = db.Column(db.String(50))
    checkout_date = db.Column(db.String(50))
    source = db.Column(db.String(50))
    room_number = db.Column(db.String(10))
    paid_status = db.Column(db.String(20), default="Pending")
    checkin_status = db.Column(db.String(20), default="Not Checked-in")

class KitchenOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'))
    order_items = db.Column(db.String(200))
    status = db.Column(db.String(50), default="Pending")

with app.app_context():
    db.create_all()

@app.route('/')
def index():
    bookings = Booking.query.all()
    return render_template('index.html', bookings=bookings)

@app.route('/checkin/<int:booking_id>', methods=['GET', 'POST'])
def checkin(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if request.method == 'POST':
        booking.checkin_status = "Checked-in"
        db.session.commit()
        return "Check-in successful! Welcome to Dakshome."
    return render_template('booking_form.html', booking=booking)

@app.route('/generate_qr/<int:booking_id>')
def generate_qr(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    qr_link = request.url_root + f'checkin/{booking.id}'
    qr_img = qrcode.make(qr_link)
    os.makedirs('static/qr_codes', exist_ok=True)
    qr_path = f'static/qr_codes/dakshome_checkin_{booking.id}.png'
    qr_img.save(qr_path)
    return redirect(url_for('index'))

@app.route('/mark_paid/<int:booking_id>')
def mark_paid(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    booking.paid_status = "Paid"
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/checkout/<int:booking_id>')
def checkout(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    booking.checkin_status = "Checked-out"
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/kitchen', methods=['GET', 'POST'])
def kitchen():
    if request.method == 'POST':
        booking_id = request.form['booking_id']
        items = request.form['order_items']
        order = KitchenOrder(booking_id=booking_id, order_items=items)
        db.session.add(order)
        db.session.commit()
    orders = KitchenOrder.query.all()
    return render_template('kitchen.html', orders=orders)

@app.route('/update_order/<int:order_id>/<status>')
def update_order(order_id, status):
    order = KitchenOrder.query.get_or_404(order_id)
    order.status = status
    db.session.commit()
    return redirect(url_for('kitchen'))

@app.route('/report')
def report():
    import pandas as pd
    bookings = Booking.query.all()
    data = [{"Guest": b.guest_name, "Room": b.room_number, "Check-in": b.checkin_date,
             "Check-out": b.checkout_date, "Paid": b.paid_status, "Status": b.checkin_status}
            for b in bookings]
    df = pd.DataFrame(data)
    df.to_excel("Dakshome_Booking_Report.xlsx", index=False)
    return render_template('report.html', data=data)

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)

