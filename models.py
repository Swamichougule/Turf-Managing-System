"""
Database Models for Turf Booking System
Uses Flask-SQLAlchemy with SQLite.

Tables:
  - User      : Registered users (role: user / admin)
  - Turf      : Turf/ground listings managed by admin
  - Booking   : Booking records with extras and status
  - Payment   : Payment records linked to bookings
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()


# ─── User ─────────────────────────────────────────────────────────────────────

class User(db.Model, UserMixin):
    """Represents a registered user or admin."""
    __tablename__ = 'users'

    id         = db.Column(db.Integer, primary_key=True)
    username   = db.Column(db.String(80), unique=True, nullable=False)
    email      = db.Column(db.String(120), unique=True, nullable=False)
    password   = db.Column(db.String(256), nullable=False)
    phone      = db.Column(db.String(15), nullable=True)
    role       = db.Column(db.String(10), default='user')  # 'user' or 'admin'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    bookings = db.relationship('Booking', backref='user', lazy=True)

    def is_admin(self):
        return self.role == 'admin'

    def __repr__(self):
        return f'<User {self.username}>'


# ─── Turf ─────────────────────────────────────────────────────────────────────

class Turf(db.Model):
    """Represents a bookable turf or sports ground."""
    __tablename__ = 'turfs'

    id            = db.Column(db.Integer, primary_key=True)
    name          = db.Column(db.String(150), nullable=False)
    location      = db.Column(db.String(200), nullable=False)
    sport_types   = db.Column(db.String(200), nullable=False)  # comma-separated
    description   = db.Column(db.Text, nullable=True)
    price_per_hour= db.Column(db.Float, nullable=False)
    image_url     = db.Column(db.String(500), nullable=True)
    capacity      = db.Column(db.Integer, default=10)
    is_available  = db.Column(db.Boolean, default=True)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    bookings = db.relationship('Booking', backref='turf', lazy=True)

    def sport_list(self):
        """Return sports as a Python list."""
        return [s.strip() for s in self.sport_types.split(',') if s.strip()]

    def __repr__(self):
        return f'<Turf {self.name}>'


# ─── Booking ──────────────────────────────────────────────────────────────────

class Booking(db.Model):
    """Represents a user booking for a turf slot."""
    __tablename__ = 'bookings'

    id              = db.Column(db.Integer, primary_key=True)
    user_id         = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    turf_id         = db.Column(db.Integer, db.ForeignKey('turfs.id'), nullable=False)
    sport           = db.Column(db.String(50), nullable=False)

    booking_date    = db.Column(db.String(20), nullable=False)   # 'YYYY-MM-DD'
    start_time      = db.Column(db.String(10), nullable=False)   # 'HH:MM'
    end_time        = db.Column(db.String(10), nullable=False)   # 'HH:MM'
    duration_hours  = db.Column(db.Float, nullable=False, default=1.0)

    # Extras (stored as comma-separated strings)
    extras_equipment= db.Column(db.String(200), nullable=True)   # e.g. 'bat,ball'
    extras_water    = db.Column(db.Integer, default=0)           # number of bottles
    extra_lighting  = db.Column(db.Boolean, default=False)
    extra_coach     = db.Column(db.Boolean, default=False)
    extra_locker    = db.Column(db.Boolean, default=False)

    # Pricing
    base_price      = db.Column(db.Float, nullable=False, default=0)
    extras_price    = db.Column(db.Float, nullable=False, default=0)
    total_price     = db.Column(db.Float, nullable=False, default=0)

    # Status: pending / approved / rejected
    status          = db.Column(db.String(20), default='pending')

    notes           = db.Column(db.Text, nullable=True)
    created_at      = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship to payment
    payment         = db.relationship('Payment', backref='booking', uselist=False, lazy=True)

    def equipment_list(self):
        if not self.extras_equipment:
            return []
        return [e.strip() for e in self.extras_equipment.split(',') if e.strip()]

    def __repr__(self):
        return f'<Booking #{self.id} Turf={self.turf_id} User={self.user_id}>'


# ─── Payment ─────────────────────────────────────────────────────────────────

class Payment(db.Model):
    """Simulated payment record linked to a booking."""
    __tablename__ = 'payments'

    id             = db.Column(db.Integer, primary_key=True)
    booking_id     = db.Column(db.Integer, db.ForeignKey('bookings.id'), nullable=False)

    amount         = db.Column(db.Float, nullable=False)
    method         = db.Column(db.String(50), nullable=False)  # cash / card / upi / wallet
    status         = db.Column(db.String(20), default='pending')  # pending / completed / failed
    transaction_id = db.Column(db.String(100), nullable=True)  # simulated tx ID

    paid_at        = db.Column(db.DateTime, nullable=True)
    created_at     = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Payment #{self.id} ₹{self.amount} {self.status}>'
