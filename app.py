"""
Turf Booking System - Main Application Entry Point
Initializes Flask app, configures database, and registers all routes.
"""

import os
from flask import Flask
from models import db, User
from routes.auth import auth_bp
from routes.main import main_bp
from routes.booking import booking_bp
from routes.admin import admin_bp
from flask_login import LoginManager

# ─── App Factory ─────────────────────────────────────────────────────────────

def create_app():
    app = Flask(__name__)

    # Secret key for sessions (use env var in production)
    app.config['SECRET_KEY'] = os.environ.get('SESSION_SECRET', 'turf-booking-dev-secret-2024')

    # SQLite database stored in the artifact directory
    db_path = os.path.join(os.path.dirname(__file__), 'turf_booking.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # Initialize extensions
    db.init_app(app)

    # Flask-Login setup
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(booking_bp)
    app.register_blueprint(admin_bp)

    # Create all tables and seed initial data
    with app.app_context():
        db.create_all()
        _seed_data()

    return app


def _seed_data():
    """Seed default admin user and sample turfs if database is empty."""
    from models import User, Turf
    from werkzeug.security import generate_password_hash

    # Create admin user if not present
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            email='admin@turfbook.com',
            password=generate_password_hash('admin123'),
            role='admin',
            phone='9999999999'
        )
        db.session.add(admin)

    # Seed sample turfs if none exist
    if not Turf.query.first():
        turfs = [
            Turf(
                name='Green Acres Football Ground',
                location='Sector 12, Mumbai',
                sport_types='football,cricket',
                description='Premium grass turf with floodlights. Perfect for football and cricket matches.',
                price_per_hour=800,
                image_url='https://images.unsplash.com/photo-1529900748604-07564a03e7a6?w=600&q=80',
                capacity=22,
                is_available=True
            ),
            Turf(
                name='Ace Badminton Court',
                location='Koramangala, Bangalore',
                sport_types='badminton',
                description='Professional synthetic flooring, 4 courts available, air-cooled facility.',
                price_per_hour=400,
                image_url='https://images.unsplash.com/photo-1626224583764-f87db24ac4ea?w=600&q=80',
                capacity=8,
                is_available=True
            ),
            Turf(
                name='Cricket Arena',
                location='Powai, Mumbai',
                sport_types='cricket',
                description='Full-size cricket pitch with batting nets and scoreboard.',
                price_per_hour=1200,
                image_url='https://images.unsplash.com/photo-1540747913346-19e32dc3e97e?w=600&q=80',
                capacity=22,
                is_available=True
            ),
            Turf(
                name='Multi-Sport Complex',
                location='Whitefield, Bangalore',
                sport_types='football,basketball,volleyball',
                description='State-of-the-art multi-sport complex with changing rooms and café.',
                price_per_hour=1000,
                image_url='https://images.unsplash.com/photo-1487466365202-1afdb86c764e?w=600&q=80',
                capacity=30,
                is_available=True
            ),
            Turf(
                name='Tennis & Squash Club',
                location='Juhu, Mumbai',
                sport_types='tennis',
                description='Clay and hard courts, professional coaching available on request.',
                price_per_hour=600,
                image_url='https://images.unsplash.com/photo-1595435934249-5df7ed86e1c0?w=600&q=80',
                capacity=4,
                is_available=True
            ),
        ]
        for turf in turfs:
            db.session.add(turf)

    db.session.commit()


# ─── Run ─────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app = create_app()
    app.run(host='0.0.0.0', port=port, debug=False)
