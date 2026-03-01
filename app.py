import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user

app = Flask(__name__)
app.config['SECRET_KEY'] = 'kerala_bus_tracking_2026'

# This line ensures the DB is created in your main project folder for visibility
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'bus_tracking.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# ... (rest of your models and routes)

# --- DATABASE MODELS ---
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(15), nullable=False)
    role = db.Column(db.String(20), default='user')  # 'admin', 'driver', or 'user'
    
    # Regional fields for Kodungallur context
    city = db.Column(db.String(50), default='Kodungallur')
    district = db.Column(db.String(50), default='Thrissur')
    
    # Security question for password recovery
    security_answer = db.Column(db.String(100), nullable=True)

    # RELATIONSHIPS
    # Changed backref to 'passenger' to avoid naming conflicts
    bookings = db.relationship('Booking', backref='passenger', lazy=True)
    
    # One-to-one link for drivers to their assigned bus
    assigned_bus = db.relationship('Bus', backref='driver', uselist=False, lazy=True)

class Bus(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bus_name = db.Column(db.String(100), nullable=False)
    bus_number = db.Column(db.String(20), unique=True, nullable=False)
    driver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    route_from = db.Column(db.String(100), nullable=False)
    route_to = db.Column(db.String(100), nullable=False)
    base_price = db.Column(db.Float, default=10.0)
    lat = db.Column(db.Float, default=10.1915) # Default: Kodungallur
    lng = db.Column(db.Float, default=76.2155)
    status = db.Column(db.String(20), default="Stopped")
    bookings = db.relationship('Booking', backref='bus', lazy=True)

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_name = db.Column(db.String(50))
    subject = db.Column(db.String(100))
    content = db.Column(db.Text)

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    
    # Foreign Keys
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    bus_id = db.Column(db.Integer, db.ForeignKey('bus.id'), nullable=False)
    
    # Ticket Information
    ticket_price = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='Pending')  # Pending, Approved, Cancelled
    
    # Note: The 'passenger' attribute is automatically created here 
    # by the backref in the User class.

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- AUTHENTICATION ROUTES ---

@app.route('/')
def landing():
    return render_template('landing.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        
        # Check if Username or Email already exists
        existing_user = User.query.filter((User.username == username) | (User.email == email)).first()
        if existing_user:
            flash('Username or Email already exists!')
            return redirect(url_for('register'))

        # Create new user with all detailed fields
        new_user = User(
            username=username,
            password=request.form.get('password'),
            role=request.form.get('role'),
            email=email,
            phone=request.form.get('phone'),
            city=request.form.get('city'),
            district=request.form.get('district'),
            security_answer=request.form.get('security_answer')
        )
        
        db.session.add(new_user)
        db.session.commit()
        flash('Registration successful! Please login.')
        return redirect(url_for('login'))
        
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form.get('username')).first()
        if user and user.password == request.form.get('password') and user.role == request.form.get('role'):
            login_user(user)
            if user.role == 'admin': return redirect(url_for('admin_dashboard'))
            if user.role == 'driver': return redirect(url_for('driver_dashboard'))
            return redirect(url_for('user_dashboard'))
        flash('Invalid credentials or role selection.')
    return render_template('login.html')

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        username = request.form.get('username')
        answer = request.form.get('answer')
        new_pwd = request.form.get('new_password')

        user = User.query.filter_by(username=username).first()

        if user and user.security_answer.lower() == answer.lower():
            user.password = new_pwd
            db.session.commit()
            flash('Password updated successfully! Please login.')
            return redirect(url_for('login'))
        else:
            flash('Invalid username or security answer.')
            
    return render_template('forgot_password.html')

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('landing'))

# --- USER MODULE ROUTES ---

@app.route('/user_dashboard')
@login_required
def user_dashboard():
    buses = Bus.query.all()
    bookings = Booking.query.filter_by(user_id=current_user.id).all()
    return render_template('user/user_dashboard.html', buses=buses, bookings=bookings)

@app.route('/search_bus')
@login_required
def search_bus():
    src = request.args.get('source', '')
    dest = request.args.get('destination', '')
    buses = Bus.query.filter(Bus.route_from.contains(src), Bus.route_to.contains(dest)).all()
    return render_template('user/search_bus.html', buses=buses, source=src, destination=dest)

@app.route('/book_ticket/<int:bus_id>', methods=['POST'])
@login_required
def book_ticket(bus_id):
    bus = Bus.query.get_or_404(bus_id)
    
    # Create the booking entry
    new_booking = Booking(
        user_id=current_user.id,
        bus_id=bus.id,
        ticket_price=bus.base_price,
        status='Pending'  # This will show up on your Admin Dashboard
    )
    
    try:
        db.session.add(new_booking)
        db.session.commit()
        flash(f'Ticket requested for {bus.bus_name}! Awaiting Admin approval.')
    except Exception as e:
        db.session.rollback()
        flash('Error processing your booking. Please try again.')
    
    return redirect(url_for('user_dashboard'))

@app.route('/view_ticket/<int:id>')
@login_required
def view_ticket(id):
    booking = Booking.query.get_or_404(id)
    
    # Security: Ensure only the ticket owner can view it
    if booking.user_id != current_user.id:
        flash("Unauthorized access!")
        return redirect(url_for('booking_history'))
        
    return render_template('user/view_ticket.html', booking=booking)


@app.route('/contact', methods=['GET', 'POST'])
@login_required
def contact():
    if request.method == 'POST':
        new_msg = Message(
            sender_name=current_user.username,
            subject=request.form.get('subject'),
            content=request.form.get('message')
        )
        db.session.add(new_msg)
        db.session.commit()
        flash('Support request sent! We will get back to you soon.')
        return redirect(url_for('user_dashboard'))
    return render_template('user/contact.html')

@app.route('/booking_history')
@login_required
def booking_history():
    # Only show bookings for the logged-in passenger
    user_bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.id.desc()).all()
    return render_template('user/bookings.html', bookings=user_bookings)


@app.route('/live_track/<int:bus_id>')
@login_required
def live_track(bus_id):
    bus = Bus.query.get_or_404(bus_id)
    
    # Only move the bus if it is "On Trip"
    if bus.status == "On Trip":
        # Simulate slow movement by adding a small decimal to coordinates
        # 0.001 is roughly 111 meters
        bus.lat += 0.0005 
        bus.lng += 0.0005
        
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()

    return render_template('user/live_track.html', bus=bus)

@app.route('/get_bus_location/<int:bus_id>')
def get_bus_location(bus_id):
    bus = Bus.query.get_or_404(bus_id)
    return jsonify({"lat": bus.lat, "lng": bus.lng, "status": bus.status})

# --- DRIVER MODULE ROUTES ---

@app.route('/driver_dashboard')
@login_required
def driver_dashboard():
    # Security: Ensure only drivers can access this area
    if current_user.role != 'driver':
        return redirect(url_for('landing'))
    
    # Check if this driver is assigned to any bus
    assigned_bus = Bus.query.filter_by(driver_id=current_user.id).first()
    
    # If no bus is assigned, the 'bus' variable will be None
    return render_template('driver/driver_dashboard.html', bus=assigned_bus)

@app.route('/update_location', methods=['POST'])
def update_location():
    bus_id = request.form.get('bus_id')
    bus = Bus.query.get(bus_id)
    if bus:
        bus.lat = float(request.form.get('lat'))
        bus.lng = float(request.form.get('lng'))
        bus.status = request.form.get('status', 'Running')
        db.session.commit()
        return jsonify({"msg": "Updated"})
    return jsonify({"msg": "Error"}), 404

@app.route('/emergency_alert', methods=['POST'])
def emergency_alert():
    return jsonify({"msg": "Admin Alerted!"})

# --- ADMIN MODULE ROUTES ---

@app.route('/admin_dashboard')
@login_required
def admin_dashboard():
    # Security: Only allow the unique admin account
    if current_user.role != 'admin':
        return redirect(url_for('landing'))
    
    # Calculate live counts from the database
    passenger_count = User.query.filter_by(role='user').count()
    driver_count = User.query.filter_by(role='driver').count()
    bus_count = Bus.query.count()
    
    # Fetch pending bookings for the approval table
    pending_bookings = Booking.query.filter_by(status='Pending').all()
    
    return render_template('admin/admin_dashboard.html', 
                           passengers=passenger_count, 
                           drivers=driver_count, 
                           buses=bus_count,
                           bookings=pending_bookings)

@app.route('/manage_buses')
@login_required
def manage_buses():
    if current_user.role != 'admin':
        return redirect(url_for('landing'))
    
    # Fetch all buses to display in the table
    all_buses = Bus.query.all()
    # Fetch only users with 'driver' role to populate the dropdown
    all_drivers = User.query.filter_by(role='driver').all()
    
    return render_template('admin/manage_buses.html', buses=all_buses, drivers=all_drivers)

@app.route('/admin/add_bus', methods=['POST'])
@login_required
def add_bus():
    if current_user.role == 'admin':
        new_bus = Bus(
            bus_name=request.form.get('name'),
            bus_number=request.form.get('number'),
            route_from=request.form.get('from'),
            route_to=request.form.get('to'),
            base_price=float(request.form.get('price')),
            # Capture the assigned driver ID
            driver_id=request.form.get('driver_id'), 
            lat=10.2230, 
            lng=76.2020,
            status="Stopped"
        )
        db.session.add(new_bus)
        db.session.commit()
        flash('Bus created and driver assigned!')
    return redirect(url_for('manage_buses'))

@app.route('/admin/delete_bus/<int:id>')
@login_required
def delete_bus(id):
    # Only the unique admin can delete fleet assets
    if current_user.role == 'admin':
        bus_to_delete = Bus.query.get(id)
        
        if bus_to_delete:
            try:
                db.session.delete(bus_to_delete)
                db.session.commit()
                flash(f'Bus {bus_to_delete.bus_name} removed from fleet.')
            except Exception as e:
                db.session.rollback()
                flash('Error: Could not delete bus. It might be linked to existing bookings.')
        else:
            flash('Bus not found.')
            
    return redirect(url_for('manage_buses'))

@app.route('/admin/approve/<int:id>')
@login_required
def approve_booking(id):
    # Security: Ensure only the unique admin can approve tickets
    if current_user.role == 'admin':
        booking = Booking.query.get(id)
        if booking:
            try:
                booking.status = 'Approved'
                db.session.commit()
                flash(f'Ticket for {booking.user.username} has been confirmed!')
            except Exception as e:
                db.session.rollback()
                flash('Error updating booking status.')
        else:
            flash('Booking not found.')
            
    return redirect(url_for('admin_dashboard'))

@app.route('/update_status/<int:bus_id>', methods=['POST'])
@login_required
def update_status(bus_id):
    # Security: Ensure the user is a driver and is assigned to this specific bus
    if current_user.role == 'driver':
        bus = Bus.query.filter_by(id=bus_id, driver_id=current_user.id).first()
        
        if bus:
            new_status = request.form.get('status')
            try:
                bus.status = new_status
                db.session.commit()
                flash(f'Bus status updated to: {new_status}')
            except Exception as e:
                db.session.rollback()
                flash('Database error: Could not update status.')
        else:
            flash('Unauthorized: You can only update your assigned bus.')
    else:
        flash('Access Denied: Drivers only.')

    return redirect(url_for('driver_dashboard'))

@app.route('/admin/reset_bus/<int:id>')
@login_required
def reset_bus(id):
    if current_user.role == 'admin':
        bus = Bus.query.get_or_404(id)
        try:
            # Reset to original Kodungallur coordinates
            bus.lat = 10.2230 
            bus.lng = 76.2020
            bus.status = "Stopped"
            db.session.commit()
            flash(f'Route for {bus.bus_name} has been reset to start.')
        except Exception as e:
            db.session.rollback()
            flash('Error resetting route.')
            
    return redirect(url_for('manage_buses'))

@app.route('/admin/cancel/<int:id>')
@login_required
def cancel_booking(id):
    # Only the unique admin account can cancel tickets
    if current_user.role == 'admin':
        booking = Booking.query.get(id)
        if booking:
            try:
                booking.status = 'Cancelled'
                db.session.commit()
                flash(f'Booking for {booking.user.username} has been cancelled.')
            except Exception as e:
                db.session.rollback()
                flash('Error: Could not cancel the booking.')
        else:
            flash('Booking not found.')
            
    return redirect(url_for('admin_dashboard'))

@app.route('/admin_messages')
@login_required
def admin_messages():
    if current_user.role != 'admin':
        return redirect(url_for('landing'))
    # Fetch messages from newest to oldest
    msgs = Message.query.order_by(Message.id.desc()).all()
    return render_template('admin/messages.html', messages=msgs)

@app.route('/admin/delete_message/<int:id>')
@login_required
def delete_message(id):
    if current_user.role == 'admin':
        msg = Message.query.get(id)
        if msg:
            db.session.delete(msg)
            db.session.commit()
            flash('Message deleted.')
    return redirect(url_for('admin_messages'))

@app.route('/manage_users')
@login_required
def manage_users():
    # Only allow access if the logged-in user is an Admin
    if current_user.role != 'admin':
        return redirect(url_for('landing'))
    
    # Retrieve all users except the admin to show in the list
    all_users = User.query.all()
    return render_template('admin/manage_users.html', users=all_users)

@app.route('/admin/delete_user/<int:id>')
@login_required
def delete_user(id):
    if current_user.role == 'admin':
        user_to_delete = User.query.get(id)
        # Prevent the admin from deleting their own account
        if user_to_delete and user_to_delete.role != 'admin':
            db.session.delete(user_to_delete)
            db.session.commit()
            flash(f'Account for {user_to_delete.username} has been removed.')
    return redirect(url_for('manage_users'))

@app.route('/api/bus_location/<int:bus_id>')
def bus_location_api(bus_id):
    # Fetch the bus or return a 404 error if it doesn't exist
    bus = Bus.query.get_or_404(bus_id)
    
    # Return the data as JSON for the JavaScript fetch() in live_track.html
    return {
        "lat": bus.lat,
        "lng": bus.lng,
        "status": bus.status
    }

# --- INITIALIZATION ---

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Automatically recreate the admin account if it's missing
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                password='admin123', # Change this to your preferred password
                role='admin',
                email='admin@buslive.com',
                phone='0000000000',
                city='Kodungallur',
                district='Thrissur'
            )
            db.session.add(admin)
            db.session.commit()
            print("Admin account created successfully!")
    app.run(debug=True)