"""
Admin Routes: Dashboard, Booking Management, Turf CRUD, User Listing
Access is restricted to users with role='admin'.
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from functools import wraps
from models import db, User, Turf, Booking, Payment

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


# ─── Admin-only decorator ────────────────────────────────────────────────────

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('Admin access required.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


# ─── Dashboard ───────────────────────────────────────────────────────────────

@admin_bp.route('/')
@login_required
@admin_required
def dashboard():
    """Admin overview with stats and recent activity."""
    total_users    = User.query.filter_by(role='user').count()
    total_turfs    = Turf.query.count()
    total_bookings = Booking.query.count()
    pending        = Booking.query.filter_by(status='pending').count()
    approved       = Booking.query.filter_by(status='approved').count()
    rejected       = Booking.query.filter_by(status='rejected').count()
    total_revenue  = db.session.query(db.func.sum(Payment.amount)).filter_by(status='completed').scalar() or 0

    recent_bookings = (
        Booking.query
        .order_by(Booking.created_at.desc())
        .limit(10)
        .all()
    )

    return render_template(
        'admin/dashboard.html',
        stats={
            'users':    total_users,
            'turfs':    total_turfs,
            'bookings': total_bookings,
            'pending':  pending,
            'approved': approved,
            'rejected': rejected,
            'revenue':  total_revenue
        },
        recent_bookings=recent_bookings
    )


# ─── Bookings Management ─────────────────────────────────────────────────────

@admin_bp.route('/bookings')
@login_required
@admin_required
def bookings():
    """List all bookings with filters."""
    status_filter = request.args.get('status', '')
    query = Booking.query.order_by(Booking.created_at.desc())
    if status_filter in ('pending', 'approved', 'rejected'):
        query = query.filter_by(status=status_filter)
    all_bookings = query.all()
    return render_template('admin/bookings.html', bookings=all_bookings, status_filter=status_filter)


@admin_bp.route('/booking/<int:booking_id>/approve')
@login_required
@admin_required
def approve_booking(booking_id):
    """Approve a pending booking."""
    booking = Booking.query.get_or_404(booking_id)
    if booking.status != 'pending':
        flash('Only pending bookings can be approved.', 'warning')
    else:
        booking.status = 'approved'
        db.session.commit()
        flash(f'Booking #{booking_id} approved.', 'success')
    return redirect(url_for('admin.bookings'))


@admin_bp.route('/booking/<int:booking_id>/reject')
@login_required
@admin_required
def reject_booking(booking_id):
    """Reject a pending booking."""
    booking = Booking.query.get_or_404(booking_id)
    if booking.status not in ('pending', 'approved'):
        flash('Cannot reject this booking.', 'warning')
    else:
        booking.status = 'rejected'
        db.session.commit()
        flash(f'Booking #{booking_id} rejected.', 'danger')
    return redirect(url_for('admin.bookings'))


# ─── Turf Management ─────────────────────────────────────────────────────────

@admin_bp.route('/turfs')
@login_required
@admin_required
def turfs():
    """List all turfs."""
    all_turfs = Turf.query.order_by(Turf.created_at.desc()).all()
    return render_template('admin/turfs.html', turfs=all_turfs)


@admin_bp.route('/turf/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_turf():
    """Add a new turf."""
    if request.method == 'POST':
        name          = request.form.get('name', '').strip()
        location      = request.form.get('location', '').strip()
        sport_types   = request.form.getlist('sport_types')
        description   = request.form.get('description', '').strip()
        price         = request.form.get('price_per_hour', 0)
        capacity      = request.form.get('capacity', 10)
        image_url     = request.form.get('image_url', '').strip()
        is_available  = 'is_available' in request.form

        if not name or not location or not sport_types:
            flash('Name, location, and at least one sport are required.', 'danger')
            return render_template('admin/turf_form.html', turf=None)

        try:
            price    = float(price)
            capacity = int(capacity)
        except ValueError:
            flash('Invalid price or capacity value.', 'danger')
            return render_template('admin/turf_form.html', turf=None)

        turf = Turf(
            name          = name,
            location      = location,
            sport_types   = ','.join(sport_types),
            description   = description,
            price_per_hour= price,
            capacity      = capacity,
            image_url     = image_url,
            is_available  = is_available
        )
        db.session.add(turf)
        db.session.commit()
        flash(f'Turf "{name}" added successfully.', 'success')
        return redirect(url_for('admin.turfs'))

    return render_template('admin/turf_form.html', turf=None)


@admin_bp.route('/turf/<int:turf_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_turf(turf_id):
    """Edit an existing turf."""
    turf = Turf.query.get_or_404(turf_id)

    if request.method == 'POST':
        turf.name          = request.form.get('name', turf.name).strip()
        turf.location      = request.form.get('location', turf.location).strip()
        turf.description   = request.form.get('description', '').strip()
        turf.image_url     = request.form.get('image_url', '').strip()
        turf.is_available  = 'is_available' in request.form

        sport_types = request.form.getlist('sport_types')
        if sport_types:
            turf.sport_types = ','.join(sport_types)

        try:
            turf.price_per_hour = float(request.form.get('price_per_hour', turf.price_per_hour))
            turf.capacity       = int(request.form.get('capacity', turf.capacity))
        except ValueError:
            flash('Invalid price or capacity.', 'danger')
            return render_template('admin/turf_form.html', turf=turf)

        db.session.commit()
        flash(f'Turf "{turf.name}" updated.', 'success')
        return redirect(url_for('admin.turfs'))

    return render_template('admin/turf_form.html', turf=turf)


@admin_bp.route('/turf/<int:turf_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_turf(turf_id):
    """Delete a turf (soft – marks as unavailable if it has bookings, else hard delete)."""
    turf = Turf.query.get_or_404(turf_id)

    if turf.bookings:
        turf.is_available = False
        db.session.commit()
        flash(f'Turf "{turf.name}" has existing bookings – it has been marked as unavailable.', 'warning')
    else:
        db.session.delete(turf)
        db.session.commit()
        flash(f'Turf "{turf.name}" deleted.', 'success')

    return redirect(url_for('admin.turfs'))


# ─── User Management ─────────────────────────────────────────────────────────

@admin_bp.route('/users')
@login_required
@admin_required
def users():
    """List all registered users."""
    all_users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=all_users)
