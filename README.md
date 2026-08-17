# Two-Factor Authentication (2FA) System

A secure, production-ready Flask-based two-factor authentication system with email OTP verification, user management, and admin monitoring panel.

## Features

### User Features
- **User Registration**: Create new accounts with email and password
- **Secure Login**: Password-based authentication with brute-force protection
- **Email OTP Verification**: 6-digit one-time passwords sent via email (60-second expiration)
- **Dashboard**: View account information and login activity
- **Session Management**: Secure HTTP-only cookies with same-site protection

### Security Features
- **Bcrypt Password Hashing**: 12-round salt for maximum security
- **Brute Force Protection**: 5 failed attempts limit within 15 minutes
- **Input Validation & Sanitization**: Prevents SQL injection and XSS attacks
- **Parameterized Queries**: All database queries use parameterized statements
- **Secure Cookies**: HTTP-only and same-site flags enabled
- **CSRF Protection Ready**: Foundation for token-based CSRF protection
- **IP Address Logging**: Track login attempts by IP address

### Admin Features
- **User Management**: View all users, assign/revoke admin roles
- **User Deletion**: Remove users from the system
- **Login Activity Monitoring**: Detailed logs of all login attempts
- **System Statistics**: Track total users and login attempts

## Project Structure

```
flask-2fa-system/
├── app.py                          # Main Flask application
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variables template
├── README.md                       # This file
├── templates/                      # HTML templates
│   ├── base.html                  # Base template with navigation
│   ├── login.html                 # Login page
│   ├── register.html              # Registration page
│   ├── verify_otp.html            # OTP verification page
│   ├── dashboard.html             # User dashboard
│   ├── admin_dashboard.html       # Admin dashboard overview
│   ├── admin_users.html           # Admin user management
│   ├── admin_logs.html            # Admin login logs
│   ├── 404.html                   # Not found error page
│   └── 500.html                   # Server error page
└── static/                         # Static files
    ├── css/
    │   └── style.css              # Main stylesheet
    └── js/
        └── main.js                # Client-side JavaScript

```

## Installation

### 1. Clone/Download the Project
```bash
cd flask-2fa-system
```

### 2. Create Virtual Environment (Recommended)
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
```bash
# Copy the example file
cp .env.example .env

# Edit .env with your configuration
nano .env  # or use your preferred editor
```

### 5. Configure SMTP (Optional but Recommended)

For email OTP delivery, configure SMTP settings in `.env`:

#### Using Gmail
1. Enable 2-Step Verification on your Google Account
2. Create an [App Password](https://myaccount.google.com/apppasswords)
3. Update `.env`:
   ```
   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=587
   SENDER_EMAIL=your-email@gmail.com
   SENDER_PASSWORD=your-app-password
   ```

#### Using Other Email Providers
- **Outlook/Hotmail**: `smtp.outlook.com` (port 587)
- **Office 365**: `smtp.office365.com` (port 587)
- **SendGrid**: `smtp.sendgrid.net` (port 587)
- **AWS SES**: `email-smtp.region.amazonaws.com` (port 587)

#### Development Mode (No SMTP Required)
Leave SMTP settings empty in `.env`. OTP codes will be printed to console logs for testing.

### 6. Initialize Database
```bash
python app.py
```

This will automatically create:
- SQLite database (`2fa_system.db`)
- Required tables (users, otps, login_logs)
- Default admin account (username: `admin`, password: `Admin@123456`)

### 7. Run the Application
```bash
python app.py
```

The application will be available at `http://localhost:5000`

## Default Admin Credentials

After initialization, you can log in with:
- **Username**: `admin`
- **Password**: `Admin@123456`

**Important**: Change the admin password immediately after first login!

## User Workflows

### Registration
1. Click "Create one" on the login page
2. Enter username (min 3 characters), email, and password (min 8 characters)
3. Confirm password
4. Account is created and ready for login

### Login with 2FA
1. Enter username and password
2. System sends 6-digit OTP to registered email
3. Enter OTP within 60 seconds
4. Access granted if OTP is correct

### Failed Login Attempts
- Maximum 3 incorrect OTP attempts per login session
- Maximum 5 failed password attempts within 15 minutes
- Users can try again after the cooldown period

## Database Schema

### Users Table
- `id`: Primary key
- `username`: Unique username
- `email`: User's email address
- `password_hash`: Bcrypt hashed password
- `is_admin`: Admin role flag
- `created_at`: Account creation timestamp
- `updated_at`: Last update timestamp

### OTPs Table
- `id`: Primary key
- `user_id`: Foreign key to users
- `code`: 6-digit OTP code
- `is_verified`: Verification status
- `attempts`: Failed verification attempts
- `created_at`: OTP creation time
- `expires_at`: OTP expiration time (60 seconds)

### Login Logs Table
- `id`: Primary key
- `user_id`: Foreign key to users
- `ip_address`: Client's IP address
- `user_agent`: Browser/client information
- `status`: 'failed', 'otp_verified', 'success'
- `attempt_timestamp`: When the attempt occurred

## API Endpoints

### Authentication Routes
- `GET/POST /` - Home (redirects to dashboard or login)
- `GET/POST /register` - User registration
- `GET/POST /login` - User login
- `GET/POST /verify-otp` - OTP verification
- `GET /logout` - Logout

### User Routes (Requires Login)
- `GET /dashboard` - User dashboard
- `GET /api/user` - Get current user info (JSON)
- `GET /api/logs` - Get user's login logs (JSON)

### Admin Routes (Requires Admin)
- `GET /admin` - Admin dashboard
- `GET /admin/users` - User management
- `GET /admin/logs` - Login activity logs
- `POST /admin/user/<id>/toggle-admin` - Toggle user's admin status
- `POST /admin/user/<id>/delete` - Delete a user

## Security Best Practices

### Implemented
✅ Bcrypt password hashing with 12-round salt
✅ Parameterized SQL queries
✅ Input validation and sanitization
✅ HTTP-only and same-site cookies
✅ Brute-force protection
✅ IP address logging
✅ Time-limited OTP codes (60 seconds)
✅ Failed attempt tracking
✅ Secure session management

### Recommended for Production
1. Use HTTPS/SSL certificates
2. Set `FLASK_ENV=production`
3. Use a production WSGI server (Gunicorn, uWSGI)
4. Store database on encrypted drives
5. Enable database backups
6. Set strong SECRET_KEY in environment
7. Use environment variables for all sensitive data
8. Implement rate limiting on login endpoints
9. Add CSRF token validation for form submissions
10. Consider adding email verification for new registrations
11. Implement account lockout mechanisms
12. Add two-step verification recovery codes
13. Set up monitoring and alerting

## Configuration Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `FLASK_ENV` | Environment mode (development/production) | development | No |
| `SECRET_KEY` | Session encryption key | dev-secret-key | Yes (change in prod) |
| `SQLALCHEMY_DATABASE_URI` | Database connection string | sqlite:///2fa_system.db | No |
| `SMTP_SERVER` | SMTP server address | - | No |
| `SMTP_PORT` | SMTP port | 587 | No |
| `SENDER_EMAIL` | Email sender address | - | No |
| `SENDER_PASSWORD` | Email password/app password | - | No |

## Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'flask'"
**Solution**: Install requirements: `pip install -r requirements.txt`

### Issue: Database locked error
**Solution**: Delete `2fa_system.db` and restart the application to reinitialize

### Issue: Emails not being sent
**Solution**: 
- Verify SMTP settings in `.env`
- For Gmail, ensure App Password is used (not regular password)
- Check firewall/network allows port 587
- OTP will appear in console if SMTP is not configured

### Issue: Admin credentials not working
**Solution**: 
- Reinitialize database: delete `2fa_system.db` and restart
- Check console output for generated credentials

### Issue: Session expires immediately
**Solution**: 
- Ensure `SECRET_KEY` is set in environment
- Check browser cookie settings
- Verify `FLASK_ENV` is correct

## Development Tips

### Testing with Sample Data
1. Register multiple test accounts
2. Use different passwords and emails
3. Test login flow with OTP verification
4. Switch to admin account to view logs

### Debugging
- Enable debug logs: Check console output during development
- Use browser DevTools for client-side debugging
- Check Flask terminal for server-side errors

### Testing OTP Without Email
- Leave SMTP_SERVER empty in .env
- OTP codes will print to console
- Useful for local development and testing

## Future Enhancements

- [ ] Remember this device option
- [ ] SMS OTP delivery
- [ ] Backup/recovery codes
- [ ] Two-step verification
- [ ] Account lockout notifications
- [ ] IP whitelist management
- [ ] Login history filters and export
- [ ] Email verification for new registrations
- [ ] Password reset functionality
- [ ] Two-factor authentication app support (TOTP)
- [ ] Passwordless login options
- [ ] Activity dashboard charts and analytics

## License

This project is provided as-is for educational and commercial use.

## Support

For issues, questions, or improvements:
1. Review the README and error messages
2. Check browser console for client-side errors
3. Check Flask console for server-side errors
4. Verify environment variables are correctly set

## Contributing

Improvements and bug fixes are welcome. Please ensure:
- Code follows Python PEP 8 style guide
- All security best practices are maintained
- Changes are tested before submission
- Documentation is updated accordingly

---

**Version**: 1.0.0
**Last Updated**: 2024
**Status**: Production Ready
