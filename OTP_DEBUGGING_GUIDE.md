# OTP Debugging Guide

## Common "Invalid or expired OTP" Errors

### 1. OTP Already Used (Most Common)
**Symptom:** Get "Invalid or expired OTP" after successfully verifying once

**Cause:** OTPs are deleted after successful use (by design for security)

**Solution:** 
- Request a new OTP if you need to test again
- Don't reuse the same OTP twice

---

### 2. OTP Expired
**Symptom:** OTP worked initially but now shows as invalid

**Cause:** OTPs expire after 10 minutes

**Solution:**
- Request a new OTP
- Use the OTP within 10 minutes

---

### 3. Wrong Email Case
**Symptom:** OTP not found even though you just requested it

**Cause:** Email addresses are stored in lowercase in database

**Example:**
- Requested OTP for: `Test@Example.com`
- Database stores: `test@example.com`
- Must verify with: `test@example.com` (lowercase)

**Solution:** Always use lowercase email addresses

---

### 4. Forgot Password Flow - Using OTP in Wrong Step
**Symptom:** "Invalid or expired OTP" on reset-password step

**Cause:** Trying to skip the verify-reset-otp step

**Solution:** Follow the complete 3-step flow:
1. Request OTP (`/auth/forgot-password`)
2. Verify OTP (`/auth/verify-reset-otp`)
3. Reset password (`/auth/reset-password`)

---

## How to Debug Your OTP Issue

### Step 1: Check if OTP exists in database
```bash
# Check specific email
python /tmp/check_otp.py your-email@example.com

# Check all OTPs
python /tmp/check_otp.py
```

### Step 2: Check backend logs
```bash
# See recent OTP activity
tail -100 /var/log/supervisor/backend.err.log | grep -i "otp"
```

### Step 3: Test OTP Flow Step-by-Step

#### For Registration:
```bash
# Step 1: Request OTP
curl -X POST http://localhost:8001/api/auth/register-request \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "Test123"}'

# Step 2: Check OTP in database
python /tmp/check_otp.py test@example.com

# Step 3: Use the OTP code shown above
curl -X POST http://localhost:8001/api/auth/register-verify \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "otp": "PASTE_OTP_HERE"}'
```

#### For Forgot Password:
```bash
# Step 1: Request OTP
curl -X POST http://localhost:8001/api/auth/forgot-password \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com"}'

# Step 2: Check OTP in database
python /tmp/check_otp.py test@example.com

# Step 3: Verify OTP (IMPORTANT - Don't skip this!)
curl -X POST http://localhost:8001/api/auth/verify-reset-otp \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "otp": "PASTE_OTP_HERE"}'

# Step 4: Reset password with same OTP
curl -X POST http://localhost:8001/api/auth/reset-password \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "otp": "PASTE_OTP_HERE", "new_password": "NewPass123"}'
```

---

## Quick Fix for Common Issues

### Issue: "I registered successfully but now can't login"
**Solution:** You're already registered. Just use the login endpoint:
```bash
curl -X POST http://localhost:8001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "Test123"}'
```

### Issue: "OTP email not arriving"
**Check:**
1. Email might be in spam folder
2. Check if OTP was created in database: `python /tmp/check_otp.py your-email@example.com`
3. If OTP exists in DB but no email, check SMTP logs

**For testing without email:**
- Use the diagnostic tool to get OTP directly from database
- Copy the OTP code and use it in your request

### Issue: "OTP worked in Postman but not in frontend"
**Check:**
1. Email case sensitivity (frontend might send different case)
2. Extra spaces in email field
3. OTP might have been used already (check database)

---

## Current OTP Status

Run this anytime to check current OTPs:
```bash
python /tmp/check_otp.py
```

This will show:
- All active OTPs in database
- Their email addresses
- The actual OTP codes (for testing)
- Expiration status
- Purpose (registration or password_reset)

---

## Testing Without Real Email

If you want to test without receiving actual emails:

1. **Request OTP** (via API or frontend)
2. **Check database** for OTP code:
   ```bash
   python /tmp/check_otp.py your-email@example.com
   ```
3. **Copy the OTP code** from output
4. **Use the OTP** in your verification request

This is useful for:
- Development testing
- When email delivery is slow
- Debugging OTP issues

---

## Logs to Monitor

### Success Pattern:
```
OTP created for user@example.com (purpose: registration)
Email sent successfully to user@example.com
Registration OTP sent to user@example.com
OTP verified for user@example.com (purpose: registration)
OTP deleted for user@example.com (purpose: registration)
```

### Error Pattern:
```
Invalid OTP attempt for user@example.com
```

### How to Check:
```bash
tail -f /var/log/supervisor/backend.err.log | grep -i "otp"
```

---

## Need Help?

If you're still getting "Invalid or expired OTP":

1. ✅ Run: `python /tmp/check_otp.py your-email@example.com`
2. ✅ Check backend logs: `tail -50 /var/log/supervisor/backend.err.log | grep OTP`
3. ✅ Verify you're following the correct flow (2-step for registration, 3-step for password reset)
4. ✅ Make sure email is lowercase
5. ✅ Don't reuse OTPs that were already verified

---

**Last Updated:** 2025-10-25
