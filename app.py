"""
Kalāvaah - Cultural Event Management System
Main Flask Application
"""

from flask import Flask, render_template, request, redirect, url_for, session, flash
from models import db, User, Event, Team, Registration

app = Flask(__name__)
app.config['SECRET_KEY'] = 'kalavaah-secret-key-2025'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///kalavaah.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize database
db.init_app(app)


def seed_database():
    """Seed the database with sample cultural events"""
    # Check if events already exist
    if Event.query.count() > 0:
        return
    
    sample_events = [
        {
            'title': 'Rangoli Art Competition',
            'category': 'Art',
            'description': 'Showcase your creativity in traditional Indian rangoli art. Participants will create beautiful patterns using colored powders, flowers, and other materials. This event celebrates the rich artistic heritage of India.',
            'date': '2025-03-15',
            'is_team_event': False
        },
        {
            'title': 'Classical Music Festival',
            'category': 'Music',
            'description': 'Experience the soulful melodies of Indian classical music. This event features performances in Hindustani and Carnatic traditions. Musicians will showcase their talent with various instruments and vocal performances.',
            'date': '2025-03-20',
            'is_team_event': True
        },
        {
            'title': 'Poetry Recitation - Kavya Utsav',
            'category': 'Poetry',
            'description': 'Celebrate the beauty of Indian poetry in various languages. Participants can recite original compositions or classic works in Hindi, Sanskrit, Urdu, or regional languages. A platform for poets and poetry lovers.',
            'date': '2025-03-18',
            'is_team_event': False
        },
        {
            'title': 'Indian Heritage Quiz',
            'category': 'Indian Heritage',
            'description': 'Test your knowledge about India\'s rich cultural heritage, history, traditions, and landmarks. This team-based quiz covers various aspects of Indian culture, from ancient civilizations to modern achievements.',
            'date': '2025-03-22',
            'is_team_event': True
        }
    ]
    
    for event_data in sample_events:
        event = Event(**event_data)
        db.session.add(event)
    
    db.session.commit()
    print("Database seeded with sample events!")


# Initialize database tables and seed data
with app.app_context():
    db.create_all()
    seed_database()


@app.route('/')
def index():
    """Redirect to dashboard if logged in, else to login"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration page"""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # Validation
        if not name or not email or not password:
            flash('All fields are required!', 'error')
            return render_template('register.html')
        
        if password != confirm_password:
            flash('Passwords do not match!', 'error')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long!', 'error')
            return render_template('register.html')
        
        # Check if email already exists
        if User.query.filter_by(email=email).first():
            flash('Email already registered! Please login instead.', 'error')
            return render_template('register.html')
        
        # Create new user
        user = User(name=name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login page"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        
        if not email or not password:
            flash('Please enter both email and password!', 'error')
            return render_template('login.html')
        
        # Find user by email
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            # Set session
            session['user_id'] = user.id
            session['user_name'] = user.name
            session['user_email'] = user.email
            flash(f'Welcome back, {user.name}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password!', 'error')
            return render_template('login.html')
    
    return render_template('login.html')


@app.route('/logout')
def logout():
    """User logout"""
    if 'user_name' in session:
        name = session['user_name']
        session.clear()
        flash(f'Goodbye, {name}! You have been logged out.', 'info')
    return redirect(url_for('login'))


@app.route('/dashboard')
def dashboard():
    """Main dashboard displaying all events"""
    if 'user_id' not in session:
        flash('Please login to access the dashboard!', 'error')
        return redirect(url_for('login'))
    
    events = Event.query.order_by(Event.date).all()
    user_id = session['user_id']
    
    # Get user's registrations
    user_registrations = Registration.query.filter_by(user_id=user_id).all()
    registered_event_ids = {reg.event_id for reg in user_registrations}
    
    return render_template('dashboard.html', 
                         events=events, 
                         registered_event_ids=registered_event_ids,
                         user_name=session.get('user_name'))


@app.route('/event/<int:event_id>')
def event_detail(event_id):
    """Event detail page with registration options"""
    if 'user_id' not in session:
        flash('Please login to view event details!', 'error')
        return redirect(url_for('login'))
    
    event = Event.query.get_or_404(event_id)
    user_id = session['user_id']
    
    # Check if user is already registered
    registration = Registration.query.filter_by(user_id=user_id, event_id=event_id).first()
    
    # Get teams for this event (if team event)
    teams = []
    user_team = None
    if event.is_team_event:
        teams = Team.query.filter_by(event_id=event_id).all()
        if registration and registration.team_id:
            user_team = Team.query.get(registration.team_id)
    
    return render_template('event_detail.html', 
                         event=event, 
                         registration=registration,
                         teams=teams,
                         user_team=user_team,
                         user_id=user_id)


@app.route('/event/<int:event_id>/register', methods=['POST'])
def register_event(event_id):
    """Register for an event (individual or team)"""
    if 'user_id' not in session:
        flash('Please login to register for events!', 'error')
        return redirect(url_for('login'))
    
    event = Event.query.get_or_404(event_id)
    user_id = session['user_id']
    
    # Check if already registered
    existing_registration = Registration.query.filter_by(user_id=user_id, event_id=event_id).first()
    if existing_registration:
        flash('You are already registered for this event!', 'error')
        return redirect(url_for('event_detail', event_id=event_id))
    
    if event.is_team_event:
        # Team event registration
        action = request.form.get('action')
        
        if action == 'create_team':
            team_name = request.form.get('team_name', '').strip()
            if not team_name:
                flash('Team name is required!', 'error')
                return redirect(url_for('event_detail', event_id=event_id))
            
            # Create new team
            team = Team(
                name=team_name,
                team_code=Team.generate_team_code(),
                event_id=event_id
            )
            db.session.add(team)
            db.session.flush()  # Get team.id
            
            # Register user with the team
            registration = Registration(
                user_id=user_id,
                event_id=event_id,
                team_id=team.id
            )
            db.session.add(registration)
            db.session.commit()
            
            flash(f'Team "{team_name}" created successfully! Your team code is: {team.team_code}', 'success')
        
        elif action == 'join_team':
            team_code = request.form.get('team_code', '').strip().upper()
            if not team_code:
                flash('Team code is required!', 'error')
                return redirect(url_for('event_detail', event_id=event_id))
            
            # Find team by code
            team = Team.query.filter_by(team_code=team_code, event_id=event_id).first()
            if not team:
                flash('Invalid team code! Please check and try again.', 'error')
                return redirect(url_for('event_detail', event_id=event_id))
            
            # Register user with the team
            registration = Registration(
                user_id=user_id,
                event_id=event_id,
                team_id=team.id
            )
            db.session.add(registration)
            db.session.commit()
            
            flash(f'Successfully joined team "{team.name}"!', 'success')
        else:
            flash('Invalid action!', 'error')
            return redirect(url_for('event_detail', event_id=event_id))
    
    else:
        # Individual event registration
        registration = Registration(
            user_id=user_id,
            event_id=event_id,
            team_id=None
        )
        db.session.add(registration)
        db.session.commit()
        flash(f'Successfully registered for {event.title}!', 'success')
    
    return redirect(url_for('event_detail', event_id=event_id))


@app.route('/admin/add-event', methods=['GET', 'POST'])
def admin_add_event():
    """
    Admin route to add new events
    Note: This is for academic demonstration only - no authentication required
    """
    if request.method == 'POST':
        # Get form data
        title = request.form.get('title', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        date = request.form.get('date', '').strip()
        is_team_event = request.form.get('is_team_event') == 'yes'
        
        # Validation
        if not title or not category or not description or not date:
            flash('All fields are required!', 'error')
            return render_template('admin_add_event.html')
        
        # Validate category is one of the allowed values
        allowed_categories = ['Art', 'Music', 'Poetry', 'Indian Heritage']
        if category not in allowed_categories:
            flash(f'Category must be one of: {", ".join(allowed_categories)}', 'error')
            return render_template('admin_add_event.html')
        
        # Create new event using the Event model
        try:
            new_event = Event(
                title=title,
                category=category,
                description=description,
                date=date,
                is_team_event=is_team_event
            )
            
            # Save to database
            db.session.add(new_event)
            db.session.commit()
            
            flash(f'Event "{title}" added successfully!', 'success')
            return redirect(url_for('dashboard'))
        
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding event: {str(e)}', 'error')
            return render_template('admin_add_event.html')
    
    # GET request - display the form
    return render_template('admin_add_event.html')


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

