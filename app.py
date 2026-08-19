import os
import tempfile
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix
from datetime import datetime, timedelta, timezone
import secrets
import string
import threading
from functools import wraps
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')

# Database configuration (supports local SQLite, Vercel serverless /tmp, or cloud Postgres)
database_url = os.getenv('DATABASE_URL')
if database_url:
    if database_url.startswith('postgres://'):
        database_url = database_url.replace('postgres://', 'postgresql://', 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
else:
    # On serverless platforms (Vercel, AWS Lambda) or read-only filesystems, use /tmp
    is_serverless = os.getenv('VERCEL') or os.getenv('AWS_LAMBDA_FUNCTION_NAME') or (not os.access('.', os.W_OK))
    if is_serverless:
        tmp_db_path = os.path.join(tempfile.gettempdir(), '2fa_system.db')
        app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{tmp_db_path}'
    else:
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///2fa_system.db'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = False

# Enable ProxyFix to handle Vercel HTTPS reverse proxy
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

# Initialize database
db = SQLAlchemy(app)


# ========================
# CONTEXT PROCESSORS
# ========================

@app.context_processor
def inject_user():
    """Make current user available in all templates"""
    user = None
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
    return dict(current_user=user)


# ========================
# DATABASE MODELS
# ========================

class User(db.Model):
    """User model for storing user credentials"""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    otps = db.relationship('OTP', backref='user', lazy=True, cascade='all, delete-orphan')
    login_logs = db.relationship('LoginLog', backref='user', lazy=True, cascade='all, delete-orphan')

    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256', salt_length=12)

    def verify_password(self, password):
        """Verify password against hash"""
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        """Convert user to dictionary"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'is_admin': self.is_admin,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


class OTP(db.Model):
    """OTP model for storing one-time passwords"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    code = db.Column(db.String(6), nullable=False)
    is_verified = db.Column(db.Boolean, default=False)
    attempts = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    expires_at = db.Column(db.DateTime, nullable=False)

    def is_expired(self):
        """Check if OTP has expired"""
        return datetime.now(timezone.utc).replace(tzinfo=None) > self.expires_at.replace(tzinfo=None) if self.expires_at else True

    def is_valid(self):
        """Check if OTP is valid (not expired and not verified)"""
        return not self.is_expired() and not self.is_verified

    def to_dict(self):
        """Convert OTP to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'is_verified': self.is_verified,
            'attempts': self.attempts,
            'created_at': self.created_at.isoformat(),
            'expires_at': self.expires_at.isoformat(),
            'is_expired': self.is_expired()
        }


class LoginLog(db.Model):
    """Login log model for tracking login attempts"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    ip_address = db.Column(db.String(45), nullable=False)
    user_agent = db.Column(db.String(255))
    status = db.Column(db.String(20), nullable=False)  # 'success', 'failed', 'otp_verified'
    attempt_timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        """Convert login log to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'ip_address': self.ip_address,
            'user_agent': self.user_agent,
            'status': self.status,
            'attempt_timestamp': self.attempt_timestamp.isoformat()
        }


# ========================
# UTILITY FUNCTIONS
# ========================

def get_client_ip():
    """Get client IP address from request"""
    if request.headers.getlist("X-Forwarded-For"):
        return request.headers.getlist("X-Forwarded-For")[0]
    return request.remote_addr


def send_otp_email(email, code):
    """Send OTP via email with STARTTLS (port 587) and SSL (port 465) fallback"""
    smtp_server = os.getenv('SMTP_SERVER')
    smtp_port = int(os.getenv('SMTP_PORT', 587))
    sender_email = os.getenv('SENDER_EMAIL')
    sender_password = os.getenv('SENDER_PASSWORD')

    if not all([smtp_server, sender_email, sender_password]):
        print(f"[OTP] Email settings missing. OTP Code for {email}: {code}")
        return False

    sender_email = sender_email.strip()
    sender_password = sender_password.strip()

    message = MIMEMultipart()
    message['From'] = f"2FA System <{sender_email}>"
    message['To'] = email
    message['Subject'] = f"{code} is your 2FA verification code"

    body = f"""
    <html>
        <body style="font-family: 'Segoe UI', Arial, sans-serif; max-width: 480px; margin: auto; padding: 24px; color: #0f172a;">
            <div style="text-align: center; margin-bottom: 20px;">
                <h2 style="color: #4f46e5; margin-bottom: 8px;">🔐 Two-Factor Authentication</h2>
                <p style="color: #475569; font-size: 15px;">Use the verification code below to complete your login.</p>
            </div>
            <div style="font-size: 32px; font-weight: 800; letter-spacing: 6px;
                        background: #f1f5f9; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px;
                        text-align: center; color: #4f46e5; margin: 20px 0;">{code}</div>
            <p style="color: #64748b; font-size: 13px; text-align: center;">
                ⏱️ This code expires in <strong>5 minutes</strong>.<br>
                If you did not request this code, please ignore this email.
            </p>
        </body>
    </html>
    """
    message.attach(MIMEText(body, 'html'))

    TIMEOUT = 8  # 8s timeout for serverless

    # If configured for port 465, use SSL first
    if smtp_port == 465:
        try:
            with smtplib.SMTP_SSL(smtp_server, 465, timeout=TIMEOUT) as server:
                server.ehlo()
                server.login(sender_email, sender_password)
                server.send_message(message)
            print(f"[OTP] Email sent to {email} via SSL (port 465)")
            return True
        except Exception as e:
            print(f"[OTP] SSL attempt error: {e}")

    # Standard: try STARTTLS (port 587)
    try:
        with smtplib.SMTP(smtp_server, 587, timeout=TIMEOUT) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(sender_email, sender_password)
            server.send_message(message)
        print(f"[OTP] Email sent to {email} via STARTTLS (port 587)")
        return True
    except Exception as e1:
        print(f"[OTP] STARTTLS attempt failed: {e1}. Trying SSL on 465...")

    # Fallback to SSL port 465
    try:
        with smtplib.SMTP_SSL(smtp_server, 465, timeout=TIMEOUT) as server:
            server.ehlo()
            server.login(sender_email, sender_password)
            server.send_message(message)
        print(f"[OTP] Email sent to {email} via SSL fallback (port 465)")
        return True
    except Exception as e2:
        print(f"[ERROR] Failed to send OTP email: STARTTLS ({e1}), SSL ({e2})")
        print(f"[OTP Fallback Console] Code for {email}: {code}")
        return False


def generate_otp():
    """Generate a 6-digit OTP"""
    return ''.join([str(secrets.randbelow(10)) for _ in range(6)])


def check_brute_force(user_id, limit=5, window_minutes=15):
    """Check if user has exceeded login attempt limit"""
    time_window = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=window_minutes)
    failed_attempts = LoginLog.query.filter(
        LoginLog.user_id == user_id,
        LoginLog.status == 'failed',
        LoginLog.attempt_timestamp >= time_window
    ).count()
    return failed_attempts >= limit


def log_login_attempt(user_id, status):
    """Log a login attempt"""
    log = LoginLog(
        user_id=user_id,
        ip_address=get_client_ip(),
        user_agent=request.headers.get('User-Agent', '')[:255],
        status=status
    )
    db.session.add(log)
    db.session.commit()


def login_required(f):
    """Decorator to check if user is logged in"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """Decorator to check if user is admin"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if not user or not user.is_admin:
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function


# ========================
# ROUTES - AUTHENTICATION
# ========================

@app.route('/')
def index():
    """Home page - redirect to dashboard or login"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # Validation
        errors = []
        if not username or len(username) < 3:
            errors.append('Username must be at least 3 characters')
        if not email or '@' not in email:
            errors.append('Invalid email address')
        if not password or len(password) < 8:
            errors.append('Password must be at least 8 characters')
        if password != confirm_password:
            errors.append('Passwords do not match')
        
        if not errors:
            # Check if user already exists
            if User.query.filter_by(username=username).first():
                errors.append('Username already exists')
            if User.query.filter_by(email=email).first():
                errors.append('Email already exists')
        
        if errors:
            return render_template('register.html', errors=errors, username=username, email=email)
        
        # Create new user
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        return redirect(url_for('login', registered=True))
    
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        user = User.query.filter_by(username=username).first()
        
        if not user or not user.verify_password(password):
            if user:
                log_login_attempt(user.id, 'failed')
            return render_template('login.html', error='Invalid username or password')
        
        # Check brute force protection
        if check_brute_force(user.id):
            return render_template('login.html', error='Too many failed attempts. Please try again later.')
        
        # Generate and send OTP
        otp_code = generate_otp()
        otp = OTP(
            user_id=user.id,
            code=otp_code,
            expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(seconds=300)
        )
        db.session.add(otp)
        db.session.commit()

        # Send OTP email directly (serverless functions kill background threads after response)
        send_otp_email(user.email, otp_code)
        
        # Store user_id in session temporarily for OTP verification
        session['pending_user_id'] = user.id
        session['otp_id'] = otp.id
        
        return redirect(url_for('verify_otp'))
    
    registered = request.args.get('registered', False)
    return render_template('login.html', registered=registered)

@app.route('/dashboard/cgpa-calculator')
@login_required
def cgpa_calculator():
    user = User.query.get(session.get('user_id'))
    return render_template('cgpa_calculator.html', user=user)


@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    """OTP verification"""
    if 'pending_user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['pending_user_id']
    otp_id = session.get('otp_id')
    
    if request.method == 'POST':
        otp_code = request.form.get('otp_code', '').strip()
        
        otp = OTP.query.get(otp_id)
        user = User.query.get(user_id)
        
        if not otp or not user:
            return redirect(url_for('login'))
        
        # Check if OTP is expired
        if otp.is_expired():
            log_login_attempt(user_id, 'failed')
            return render_template('verify_otp.html', error='OTP has expired. Please login again.')
        
        # Check if OTP code matches
        if otp.code != otp_code:
            otp.attempts += 1
            db.session.commit()
            
            if otp.attempts >= 3:
                log_login_attempt(user_id, 'failed')
                return render_template('verify_otp.html', error='Too many incorrect attempts. Please login again.')
            
            return render_template('verify_otp.html', error='Invalid OTP code', attempts_left=3 - otp.attempts)
        
        # OTP verified successfully
        otp.is_verified = True
        db.session.commit()
        
        # Log successful login
        log_login_attempt(user_id, 'otp_verified')
        
        # Set session
        session['user_id'] = user_id
        session.permanent = True
        
        # Clear temporary session data
        session.pop('pending_user_id', None)
        session.pop('otp_id', None)
        
        return redirect(url_for('dashboard'))
    
    return render_template('verify_otp.html')


@app.route('/logout')
def logout():
    """User logout"""
    session.clear()
    return redirect(url_for('login'))


# ========================
# ROUTES - USER DASHBOARD
# ========================

@app.route('/dashboard')
@login_required
def dashboard():
    """User dashboard"""
    user = User.query.get(session['user_id'])
    if not user:
        return redirect(url_for('logout'))
    
    recent_logs = LoginLog.query.filter_by(user_id=user.id).order_by(LoginLog.attempt_timestamp.desc()).limit(10).all()
    
    return render_template('dashboard.html', user=user, recent_logs=recent_logs)


# ========================
# ROUTES - ADMIN PANEL
# ========================

@app.route('/admin')
@admin_required
def admin_dashboard():
    """Admin dashboard"""
    users = User.query.all()
    total_users = len(users)
    total_logins = LoginLog.query.count()
    
    return render_template('admin_dashboard.html', 
                         users=users, 
                         total_users=total_users,
                         total_logins=total_logins)


@app.route('/admin/users')
@admin_required
def admin_users():
    """Admin users list"""
    users = User.query.all()
    return render_template('admin_users.html', users=users)


@app.route('/admin/logs')
@admin_required
def admin_logs():
    """Admin login logs"""
    page = request.args.get('page', 1, type=int)
    logs = LoginLog.query.order_by(LoginLog.attempt_timestamp.desc()).paginate(page=page, per_page=50)
    return render_template('admin_logs.html', logs=logs)


@app.route('/admin/user/<int:user_id>/toggle-admin', methods=['POST'])
@admin_required
def toggle_admin(user_id):
    """Toggle admin status for a user"""
    if user_id == session['user_id']:
        return jsonify({'error': 'Cannot change your own admin status'}), 400
    
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    user.is_admin = not user.is_admin
    db.session.commit()
    
    return jsonify({'success': True, 'is_admin': user.is_admin})


@app.route('/admin/user/<int:user_id>/delete', methods=['POST'])
@admin_required
def delete_user(user_id):
    """Delete a user"""
    if user_id == session['user_id']:
        return jsonify({'error': 'Cannot delete yourself'}), 400
    
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    username = user.username
    db.session.delete(user)
    db.session.commit()
    
    return jsonify({'success': True, 'message': f'User {username} deleted successfully'})


# ========================
# ROUTES - API
# ========================

@app.route('/api/user')
@login_required
def api_user():
    """Get current user info"""
    user = User.query.get(session['user_id'])
    if not user:
        return jsonify({'error': 'User not found'}), 404
    return jsonify(user.to_dict())


@app.route('/api/logs')
@login_required
def api_logs():
    """Get user's login logs"""
    user_id = session['user_id']
    logs = LoginLog.query.filter_by(user_id=user_id).order_by(LoginLog.attempt_timestamp.desc()).limit(10).all()
    return jsonify([log.to_dict() for log in logs])


# ========================
# ERROR HANDLERS
# ========================

@app.errorhandler(404)
def not_found(e):
    """Handle 404 errors"""
    return render_template('404.html'), 404


@app.errorhandler(500)
def server_error(e):
    """Handle 500 errors"""
    return render_template('500.html'), 500


# ========================
# INITIALIZATION
# ========================

def init_db():
    """Initialize database and default admin"""
    with app.app_context():
        db.create_all()
        
        # Create admin user if it doesn't exist
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(username='admin', email='alhassanbashir132@gmail.com', is_admin=True)
            admin.set_password('Admin@123456')
            db.session.add(admin)
            db.session.commit()
            print("Admin user created: username='admin', password='Admin@123456'")


# Auto-setup database before handling any requests on Vercel
_db_initialized = False

@app.before_request
def ensure_database():
    global _db_initialized
    if not _db_initialized:
        try:
            init_db()
            _db_initialized = True
        except Exception as e:
            print(f"[DB Ensure Note]: {e}")


# Initialize database automatically on startup
try:
    init_db()
    _db_initialized = True
except Exception as e:
    print(f"[Startup DB Note]: {e}")


if __name__ == '__main__':
    app.run(debug=os.getenv('FLASK_ENV') == 'development', host='0.0.0.0', port=5000)
