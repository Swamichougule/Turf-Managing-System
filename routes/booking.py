"""
Booking Routes: View turf, create booking, simulated payment
"""

import uuid
import io
import base64
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, send_file
from flask_login import login_required, current_user
from models import db, Turf, Booking, Payment
import qrcode

booking_bp = Blueprint('booking', __name__)

# ─── Extras pricing config ────────────────────────────────────────────────────
EQUIPMENT_PRICES = {
    'bat':    150,
    'ball':    80,
    'racket': 100,
    'gloves':  60,
    'pads':    80,
    'helmet':  50,
}
WATER_BOTTLE_PRICE  = 30     # per bottle
LIGHTING_PRICE      = 200    # flat per session
COACH_PRICE         = 500    # flat per session
LOCKER_PRICE        = 100    # flat per session


def get_booked_slots(turf_id, booking_date):
    """Get booked time slots for a turf on a specific date."""
    bookings = Booking.query.filter_by(turf_id=turf_id, booking_date=booking_date).all()
    booked_slots = set()
    
    for booking in bookings:
        # Parse start time (HH:MM)
        start_hour = int(booking.start_time.split(':')[0])
        end_hour = start_hour + int(booking.duration_hours)
        
        # Mark all hours in the slot as booked
        for hour in range(start_hour, end_hour):
            booked_slots.add(f'{hour:02d}:00')
    
    return booked_slots


@booking_bp.route('/turf/<int:turf_id>')
def turf_detail(turf_id):
    """Show turf detail and a booking form."""
    turf = Turf.query.get_or_404(turf_id)

    # Available time slots (07:00 – 22:00, 1-hour blocks)
    slots = [f'{h:02d}:00' for h in range(7, 22)]
    
    # Get today's booked slots
    from datetime import date
    today = date.today().isoformat()
    booked_today = get_booked_slots(turf_id, today)

    return render_template(
        'booking/turf_detail.html',
        turf=turf,
        slots=slots,
        booked_today=booked_today,
        equipment_prices=EQUIPMENT_PRICES,
        water_price=WATER_BOTTLE_PRICE,
        lighting_price=LIGHTING_PRICE,
        coach_price=COACH_PRICE,
        locker_price=LOCKER_PRICE
    )


@booking_bp.route('/turf/<int:turf_id>/availability', methods=['POST'])
@login_required
def check_availability(turf_id):
    """AJAX endpoint – return booked slots for a given date."""
    data = request.get_json()
    booking_date = data.get('booking_date')
    
    booked_slots = get_booked_slots(turf_id, booking_date)
    
    return jsonify({
        'booked_slots': list(booked_slots),
        'available_slots': [f'{h:02d}:00' for h in range(7, 22) if f'{h:02d}:00' not in booked_slots]
    })


@booking_bp.route('/booking/price', methods=['POST'])
@login_required
def calculate_price():
    """AJAX endpoint – return total price for selected options."""
    data = request.get_json()

    turf_id  = data.get('turf_id')
    duration = float(data.get('duration', 1))
    turf = Turf.query.get(turf_id)
    if not turf:
        return jsonify({'error': 'Turf not found'}), 404

    base = turf.price_per_hour * duration
    extras = 0

    for eq in data.get('equipment', []):
        extras += EQUIPMENT_PRICES.get(eq, 0)

    extras += int(data.get('water_bottles', 0)) * WATER_BOTTLE_PRICE
    if data.get('lighting'):
        extras += LIGHTING_PRICE
    if data.get('coach'):
        extras += COACH_PRICE
    if data.get('locker'):
        extras += LOCKER_PRICE

    return jsonify({
        'base':   base,
        'extras': extras,
        'total':  base + extras
    })


@booking_bp.route('/booking/create/<int:turf_id>', methods=['POST'])
@login_required
def create_booking(turf_id):
    """Handle booking form submission."""
    turf = Turf.query.get_or_404(turf_id)

    sport        = request.form.get('sport', '').strip()
    booking_date = request.form.get('booking_date', '').strip()
    start_time   = request.form.get('start_time', '').strip()
    duration     = float(request.form.get('duration', 1))
    notes        = request.form.get('notes', '').strip()

    # Extras
    equipment    = request.form.getlist('equipment')
    water_count  = int(request.form.get('water_bottles', 0))
    lighting     = 'lighting' in request.form
    coach        = 'coach' in request.form
    locker       = 'locker' in request.form

    # Payment
    pay_method   = request.form.get('payment_method', 'cash')

    # ── Validation ────────────────────────────────────────────────────────────
    if not sport or not booking_date or not start_time:
        flash('Please fill in all required fields.', 'danger')
        return redirect(url_for('booking.turf_detail', turf_id=turf_id))

    if duration < 1 or duration > 6:
        flash('Duration must be between 1 and 6 hours.', 'danger')
        return redirect(url_for('booking.turf_detail', turf_id=turf_id))

    # Parse end time
    try:
        start_dt = datetime.strptime(f'{booking_date} {start_time}', '%Y-%m-%d %H:%M')
    except ValueError:
        flash('Invalid date or time format.', 'danger')
        return redirect(url_for('booking.turf_detail', turf_id=turf_id))

    from datetime import timedelta
    end_dt   = start_dt + timedelta(hours=duration)
    end_time = end_dt.strftime('%H:%M')

    # Prevent past booking
    if start_dt < datetime.now():
        flash('Cannot book a slot in the past.', 'danger')
        return redirect(url_for('booking.turf_detail', turf_id=turf_id))

    # ── Double-booking check ──────────────────────────────────────────────────
    conflict = Booking.query.filter(
        Booking.turf_id    == turf_id,
        Booking.booking_date == booking_date,
        Booking.status.in_(['pending', 'approved']),
        Booking.start_time < end_time,
        Booking.end_time   > start_time
    ).first()

    if conflict:
        flash('Sorry, that time slot is already booked. Please choose another.', 'danger')
        return redirect(url_for('booking.turf_detail', turf_id=turf_id))

    # ── Calculate pricing ─────────────────────────────────────────────────────
    base_price   = turf.price_per_hour * duration
    extras_price = 0

    for eq in equipment:
        extras_price += EQUIPMENT_PRICES.get(eq, 0)
    extras_price += water_count * WATER_BOTTLE_PRICE
    if lighting:
        extras_price += LIGHTING_PRICE
    if coach:
        extras_price += COACH_PRICE
    if locker:
        extras_price += LOCKER_PRICE

    total_price = base_price + extras_price

    # ── Create Booking ────────────────────────────────────────────────────────
    booking = Booking(
        user_id          = current_user.id,
        turf_id          = turf_id,
        sport            = sport,
        booking_date     = booking_date,
        start_time       = start_time,
        end_time         = end_time,
        duration_hours   = duration,
        extras_equipment = ','.join(equipment) if equipment else '',
        extras_water     = water_count,
        extra_lighting   = lighting,
        extra_coach      = coach,
        extra_locker     = locker,
        base_price       = base_price,
        extras_price     = extras_price,
        total_price      = total_price,
        notes            = notes,
        status           = 'pending'
    )
    db.session.add(booking)
    db.session.flush()  # get booking.id before payment

    # ── Simulate Payment ──────────────────────────────────────────────────────
    # For 'cash' payment method, set status to 'pending' (to be paid at venue)
    # For other methods (upi, card, wallet), simulate instant completion
    payment_status = 'pending' if pay_method == 'cash' else 'completed'
    paid_at = None if pay_method == 'cash' else datetime.utcnow()
    
    payment = Payment(
        booking_id     = booking.id,
        amount         = total_price,
        method         = pay_method,
        status         = payment_status,
        transaction_id = f'TXN{uuid.uuid4().hex[:10].upper()}' if pay_method != 'cash' else None,
        paid_at        = paid_at
    )
    db.session.add(payment)
    db.session.commit()

    flash(f'Booking submitted! Your booking #{booking.id} is pending approval.', 'success')
    return redirect(url_for('main.dashboard'))


@booking_bp.route('/booking/<int:booking_id>')
@login_required
def booking_detail(booking_id):
    """Show a single booking's detail page."""
    booking = Booking.query.get_or_404(booking_id)

    # Users can only see their own bookings; admins see all
    if not current_user.is_admin() and booking.user_id != current_user.id:
        flash('You do not have permission to view this booking.', 'danger')
        return redirect(url_for('main.dashboard'))

    return render_template('booking/booking_detail.html', booking=booking)

@booking_bp.route('/booking/<int:booking_id>/qr-code')
@login_required
def generate_qr_code(booking_id):
    """Generate QR code for UPI payment."""
    booking = Booking.query.get_or_404(booking_id)

    # Users can only access their own QR codes; admins can see all
    if not current_user.is_admin() and booking.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403

    # Only generate QR code for online payment methods (UPI, Card, Wallet)
    if booking.payment and booking.payment.method in ['upi', 'card', 'wallet']:
        # Create UPI payment string
        # Format: upi://pay?pa=upiid&pn=Name&am=Amount&tn=Description
        # For demo: using a generic UPI address
        upi_string = f"upi://pay?pa=turfbooking@upi&pn=TurfBooking&am={booking.total_price}&tn=Booking%20{booking.id}"
        
        # Generate QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=2,
        )
        qr.add_data(upi_string)
        qr.make(fit=True)
        
        # Create image from QR code
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Save to bytes buffer
        img_io = io.BytesIO()
        img.save(img_io, 'PNG')
        img_io.seek(0)
        
        return send_file(img_io, mimetype='image/png')
    
    return jsonify({'error': 'QR code not available for this payment method'}), 400