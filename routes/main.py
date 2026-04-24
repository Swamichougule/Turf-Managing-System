"""
Main Routes: Home, Turf Listing, User Dashboard
"""

from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user
from models import Turf, Booking, Payment

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def home():
    """Home page – shows featured turfs and welcome info."""
    featured_turfs = Turf.query.filter_by(is_available=True).limit(4).all()
    return render_template('main/home.html', turfs=featured_turfs)


@main_bp.route('/turfs')
def turfs():
    """Turf listing page – shows all available turfs."""
    sport_filter = None
    all_turfs = Turf.query.filter_by(is_available=True).all()

    # Collect all unique sports across turfs
    sports = set()
    for t in Turf.query.all():
        sports.update(t.sport_list())

    return render_template('main/turfs.html', turfs=all_turfs, sports=sorted(sports))


@main_bp.route('/dashboard')
@login_required
def dashboard():
    """User dashboard – shows their bookings and quick stats."""
    if current_user.is_admin():
        return redirect(url_for('admin.dashboard'))

    user_bookings = (
        Booking.query
        .filter_by(user_id=current_user.id)
        .order_by(Booking.created_at.desc())
        .all()
    )

    # Quick stats
    total     = len(user_bookings)
    pending   = sum(1 for b in user_bookings if b.status == 'pending')
    approved  = sum(1 for b in user_bookings if b.status == 'approved')
    rejected  = sum(1 for b in user_bookings if b.status == 'rejected')
    total_spent = sum(b.total_price for b in user_bookings if b.status == 'approved')

    return render_template(
        'main/dashboard.html',
        bookings=user_bookings,
        stats={
            'total': total,
            'pending': pending,
            'approved': approved,
            'rejected': rejected,
            'total_spent': total_spent
        }
    )
