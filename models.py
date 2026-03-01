from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False) # 'admin', 'driver', 'user'

class Bus(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bus_name = db.Column(db.String(100))
    bus_number = db.Column(db.String(20))
    route_from = db.Column(db.String(100))
    route_to = db.Column(db.String(100))
    base_price = db.Column(db.Float, default=10.0)
    # Live Tracking Data
    lat = db.Column(db.Float, default=10.1915) # Example: Kodungallur Lat
    lng = db.Column(db.Float, default=76.2155) # Example: Kodungallur Lng
    status = db.Column(db.String(20), default="Stopped") # 'Running' or 'Stopped'

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    bus_id = db.Column(db.Integer, db.ForeignKey('bus.id'))
    ticket_price = db.Column(db.Float)
    status = db.Column(db.String(20), default="Pending") # 'Confirmed', 'Cancelled'

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    security_answer = db.Column(db.String(100), nullable=False) # Add this