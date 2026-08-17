# Quick Start Guide

Get the Flask 2FA System running in minutes!

## 1. Install Dependencies
```bash
pip install -r requirements.txt
```

## 2. Configure Environment
```bash
# Copy the example configuration
cp .env.example .env

# Optional: Edit .env if you want to configure SMTP
# nano .env
```

## 3. Run the Application
```bash
python app.py
```

The app will start at `http://localhost:5000`

## 4. First Steps

### Default Admin Account
- **Username**: `admin`
- **Password**: `Admin@123456`

### Try It Out
1. **Create a user account**: Click "Create one" on the login page
2. **Login**: Enter credentials (you'll be asked for OTP)
3. **Receive OTP**: Check your email or console logs
4. **Verify**: Enter the 6-digit code
5. **Success**: You're logged in!

### Admin Features
- Log in with admin account
- Visit `/admin` to access the admin panel
- View all users and their login history
- Manage user roles and delete accounts

## SMTP Configuration (Optional)

### For Gmail:
1. Enable 2-Step Verification
2. Create an [App Password](https://myaccount.google.com/apppasswords)
3. Update `.env`:
   ```
   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=587
   SENDER_EMAIL=your-email@gmail.com
   SENDER_PASSWORD=your-app-password
   ```

### Without SMTP:
Leave SMTP settings empty. OTP codes will print to console.

## Project Files

```
flask-2fa-system/
├── app.py                    # Main Flask application
├── requirements.txt          # Dependencies
├── .env.example             # Configuration template
├── README.md                # Full documentation
├── QUICKSTART.md            # This file
├── templates/               # HTML pages
│   ├── login.html
│   ├── register.html
│   ├── verify_otp.html
│   ├── dashboard.html
│   └── admin_*.html         # Admin pages
└── static/
    ├── css/style.css        # Styling
    └── js/main.js           # Client-side logic
```

## Key Features

✅ User Registration & Login
✅ 6-Digit OTP via Email
✅ Brute-Force Protection
✅ Secure Password Hashing (Bcrypt)
✅ Login Activity Monitoring
✅ Admin User Management
✅ Responsive Design
✅ Production-Ready Security

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Module not found | Run `pip install -r requirements.txt` |
| Port 5000 in use | Change port in app.py or stop other services |
| No emails sent | Leave SMTP empty for console output |
| Admin password wrong | Delete `2fa_system.db` and restart |

## Next Steps

1. Read the full [README.md](README.md) for detailed documentation
2. Customize styling in `static/css/style.css`
3. Configure SMTP for email delivery
4. Add more features as needed
5. Deploy to production (use HTTPS and a WSGI server)

## Environment Variables

| Variable | Default | Example |
|----------|---------|---------|
| FLASK_ENV | development | production |
| SECRET_KEY | dev-key | your-secret-key |
| SMTP_SERVER | - | smtp.gmail.com |
| SMTP_PORT | 587 | 587 |
| SENDER_EMAIL | - | your-email@gmail.com |
| SENDER_PASSWORD | - | your-app-password |

---

**Ready to go!** Start the app with `python app.py`
