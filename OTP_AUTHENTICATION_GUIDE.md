# OTP Authentication Guide - OutreachHub

## 📧 Email Configuration

### SMTP Account (Sends OTP Emails)
```
Service:      Gmail SMTP
Server:       smtp.gmail.com
Port:         587 (TLS)
Email:        sashadhagle@gmail.com
Display Name: OutreachHub
```

**All OTP emails are sent from: sashadhagle@gmail.com**

---

## 🔐 Authentication Flows

### 1️⃣ User Registration (2-Step with OTP) ✅

**Flow:**
```
User enters email + password
    ↓
POST /api/auth/register-request
    ↓
OTP sent to user's email (from sashadhagle@gmail.com)
    ↓
User enters 6-digit OTP
    ↓
POST /api/auth/register-verify
    ↓
Account created + JWT token + 20 free credits
```

**Frontend:** `/register` page
**Steps:**
1. User enters email and password
2. System sends OTP email
3. User checks email and enters OTP
4. Account is created

**Endpoints:**
- `POST /api/auth/register-request` - Sends OTP
  ```json
  Request: {"email": "user@example.com", "password": "pass123"}
  Response: {"success": true, "message": "OTP sent to your email"}
  ```

- `POST /api/auth/register-verify` - Creates account
  ```json
  Request: {"email": "user@example.com", "otp": "123456"}
  Response: {"access_token": "JWT", "user": {...}}
  ```

**OTP Configuration:**
- Length: 6 digits
- Expiration: 10 minutes
- Resend cooldown: 60 seconds
- Storage: MongoDB `otps` collection

---

### 2️⃣ Forgot Password (3-Step with OTP) ✅

**Flow:**
```
User enters email
    ↓
POST /api/auth/forgot-password
    ↓
OTP sent to user's email (from sashadhagle@gmail.com)
    ↓
User enters 6-digit OTP
    ↓
POST /api/auth/verify-reset-otp
    ↓
OTP marked as verified
    ↓
User enters new password
    ↓
POST /api/auth/reset-password
    ↓
Password reset successful
```

**Frontend:** `/forgot-password` page
**Steps:**
1. User enters email
2. System sends OTP email
3. User checks email and enters OTP
4. OTP is verified
5. User enters new password
6. Password is reset

**Endpoints:**
- `POST /api/auth/forgot-password` - Sends OTP
  ```json
  Request: {"email": "user@example.com"}
  Response: {"success": true, "message": "OTP sent to your email"}
  ```

- `POST /api/auth/verify-reset-otp` - Verifies OTP
  ```json
  Request: {"email": "user@example.com", "otp": "123456"}
  Response: {"success": true, "message": "OTP verified"}
  ```

- `POST /api/auth/reset-password` - Resets password
  ```json
  Request: {"email": "user@example.com", "otp": "123456", "new_password": "newpass123"}
  Response: {"success": true, "message": "Password reset successfully"}
  ```

**Bug Fix Applied:**
- Previous issue: Step 3 (reset-password) was failing after step 2 (verify-reset-otp)
- Fix: Added `check_verified_otp()` method to check for already verified OTPs
- Status: ✅ Working perfectly

---

### 3️⃣ Login (Simple - NO OTP) ✅

**Flow:**
```
User enters email + password
    ↓
POST /api/auth/login
    ↓
JWT token returned
    ↓
User logged in
```

**Frontend:** `/login` page
**Steps:**
1. User enters email and password
2. System validates credentials
3. JWT token is returned
4. User is logged in

**Endpoint:**
- `POST /api/auth/login` - Simple authentication
  ```json
  Request: {"email": "user@example.com", "password": "pass123"}
  Response: {"access_token": "JWT", "user": {...}}
  ```

**No OTP required for login** (as per requirement)

---

## 📧 OTP Email Format

### Registration OTP Email
```
From: OutreachHub <sashadhagle@gmail.com>
To: user@example.com
Subject: Verify Your OutreachHub Account

Your verification code is: 123456

This code expires in 10 minutes.
```

### Password Reset OTP Email
```
From: OutreachHub <sashadhagle@gmail.com>
To: user@example.com
Subject: Reset Your OutreachHub Password

Your password reset code is: 123456

This code expires in 10 minutes.
```

---

## 🔒 Security Features

### OTP Security
- ✅ 6-digit random numeric code
- ✅ 10-minute expiration
- ✅ 60-second resend cooldown
- ✅ One-time use (deleted after use)
- ✅ Stored in MongoDB with verification tracking
- ✅ Email enumeration protection (doesn't reveal if email exists)

### Password Security
- ✅ Minimum 6 characters required
- ✅ Bcrypt hashing with salt
- ✅ Password confirmation required
- ✅ Current password verification for changes

### Authentication Security
- ✅ JWT tokens with 24-hour expiration
- ✅ HMAC SHA256 algorithm
- ✅ Secure token storage
- ✅ Protected routes with middleware

---

## 🧪 Testing

### Test Registration Flow
```bash
# Step 1: Request OTP
curl -X POST http://localhost:8001/api/auth/register-request \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "Test123"}'

# Step 2: Check MongoDB for OTP
mongosh outreach_hub --eval 'db.otps.findOne({email: "test@example.com"})'

# Step 3: Verify with OTP
curl -X POST http://localhost:8001/api/auth/register-verify \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "otp": "123456"}'
```

### Test Forgot Password Flow
```bash
# Step 1: Request OTP
curl -X POST http://localhost:8001/api/auth/forgot-password \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com"}'

# Step 2: Verify OTP
curl -X POST http://localhost:8001/api/auth/verify-reset-otp \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "otp": "123456"}'

# Step 3: Reset Password
curl -X POST http://localhost:8001/api/auth/reset-password \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "otp": "123456", "new_password": "NewPass123"}'
```

### Test Simple Login
```bash
curl -X POST http://localhost:8001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "NewPass123"}'
```

---

## 📊 Status

**Current Status:** ✅ All flows tested and working

| Flow | OTP Required | Status | Tested |
|------|-------------|--------|--------|
| Registration | ✅ Yes (2-step) | ✅ Working | ✅ Verified |
| Forgot Password | ✅ Yes (3-step) | ✅ Working | ✅ Verified |
| Login | ❌ No | ✅ Working | ✅ Verified |

**Email Service:** ✅ Configured and sending
**SMTP Account:** sashadhagle@gmail.com
**Production Ready:** ✅ Yes

---

## 🔧 Admin Access

Admins also use the same OTP flows:
- ✅ Admin registration requires OTP
- ✅ Admin forgot password requires OTP
- ✅ Admin login is simple (no OTP)

**Default Admin:**
- Email: admin@outreachhub.com
- Password: Admin@123

---

## 📝 Notes

1. **OTP emails sent from:** sashadhagle@gmail.com
2. **Email display name:** OutreachHub
3. **OTP expiration:** 10 minutes
4. **Resend cooldown:** 60 seconds
5. **All users (including admins)** follow the same OTP flows
6. **Login does NOT require OTP** - only email + password

---

**Last Updated:** 2025-10-25
**Status:** Production Ready ✅
