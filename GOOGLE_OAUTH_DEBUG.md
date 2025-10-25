# Google OAuth Configuration Debugging Guide

## Current App Configuration ✅

**Backend Configuration:**
- CORS_ORIGINS: `https://api-redirect-fix.preview.emergentagent.com`
- Redirect URI: `https://api-redirect-fix.preview.emergentagent.com/api/gmail/callback`

**OAuth Credentials:**
- Client ID: `387382505084-m1tg4q71lulso2m33mr9a7ni8p6qddlt.apps.googleusercontent.com`
- Client Secret: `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`
- Scope: `https://www.googleapis.com/auth/gmail.compose`

**Services Status:**
- ✅ Backend: RUNNING
- ✅ Frontend: RUNNING  
- ✅ Redis: RUNNING
- ✅ 4 RQ Workers: RUNNING

---

## Error Analysis

Your error message shows:
```
redirect_uri=https://api-redirect-fix.preview.emergentagent.com/api/gmail/callback
client_id=387382505084-m1tg4q71lulso2m33mr9a7ni8p6qddlt.apps.googleusercontent.com
```

**This means:**
- ✅ App is sending the CORRECT redirect URI
- ❌ Google Cloud Console doesn't recognize this URI for this Client ID

---

## Google Cloud Console Configuration Steps

### Step 1: Access OAuth Client
1. Go to: https://console.cloud.google.com/apis/credentials
2. Find OAuth 2.0 Client ID: `387382505084-m1tg4q71lulso2m33mr9a7ni8p6qddlt`
3. Click the **Edit** (pencil) icon

### Step 2: Add Redirect URI
1. Scroll to **"Authorized redirect URIs"** section
2. Click **"+ ADD URI"**
3. Copy and paste EXACTLY:
   ```
   https://api-redirect-fix.preview.emergentagent.com/api/gmail/callback
   ```
4. Verify there are NO:
   - Extra spaces
   - Trailing slashes
   - http:// (must be https://)
5. Click **"SAVE"** at the bottom of the page

### Step 3: Wait for Propagation
- Google OAuth changes take **2-5 minutes** to propagate
- Do NOT test immediately after saving
- Wait at least 3 minutes before trying again

### Step 4: Verify Gmail API is Enabled
1. Go to: https://console.cloud.google.com/apis/library/gmail.googleapis.com
2. Check if status is **"API Enabled"**
3. If not, click **"Enable"**

### Step 5: Check OAuth Consent Screen
1. Go to: https://console.cloud.google.com/apis/credentials/consent
2. Verify OAuth consent screen is configured
3. If app is in **"Testing"** mode:
   - Add your email to "Test users"
   - Click "Add Users" and enter your email address

---

## Common Issues & Solutions

### Issue 1: Wrong Project
**Problem:** You're looking at the wrong Google Cloud project
**Solution:** 
- Check the project name in the top-left corner
- Verify it contains the OAuth client ID above

### Issue 2: Multiple Redirect URIs
**Problem:** You added the URI but didn't remove old/incorrect ones
**Solution:**
- Remove any URIs containing `localhost`
- Keep only: `https://api-redirect-fix.preview.emergentagent.com/api/gmail/callback`

### Issue 3: Not Saved Properly
**Problem:** Changes weren't saved
**Solution:**
- After adding URI, scroll to bottom and click "SAVE"
- Verify the green "Saved" message appears

### Issue 4: Testing Too Soon
**Problem:** Testing immediately after saving
**Solution:**
- Wait 3-5 minutes for Google to propagate changes
- Try in an incognito/private browser window

### Issue 5: App in "Testing" Mode
**Problem:** Your email not in test users list
**Solution:**
- Go to OAuth consent screen
- Add your email to "Test users" section

---

## Alternative: Use Your Own OAuth Credentials

If you don't have access to the Google Cloud project containing the client ID above, create new credentials:

1. Create new OAuth 2.0 Client ID in YOUR Google Cloud project
2. Add redirect URI: `https://api-redirect-fix.preview.emergentagent.com/api/gmail/callback`
3. Copy the new Client ID and Client Secret
4. Provide them to me to update the app configuration

---

## Verification Checklist

Before trying again, verify:

- [ ] Correct OAuth Client ID selected: `387382505084-m1tg4q71lulso2m33mr9a7ni8p6qddlt`
- [ ] Redirect URI added: `https://api-redirect-fix.preview.emergentagent.com/api/gmail/callback`
- [ ] No typos in the URI (copy-paste from this document)
- [ ] No trailing slash at the end
- [ ] Clicked "SAVE" button at bottom
- [ ] Waited 3-5 minutes after saving
- [ ] Gmail API is enabled in the project
- [ ] OAuth consent screen is configured
- [ ] If testing mode: your email added to test users
- [ ] Tried in incognito/private browser window

---

## Testing After Configuration

1. Clear browser cache or use incognito mode
2. Go to your app's Gmail connection page
3. Click "Connect Gmail Account"
4. You should see Google's consent screen (not an error)
5. Authorize the app
6. You'll be redirected back to: `https://api-redirect-fix.preview.emergentagent.com/api/gmail/callback`

---

## Still Having Issues?

If you've verified all the above and still getting errors:

1. **Screenshot** the OAuth client edit page showing the redirect URIs
2. **Screenshot** the error message
3. Provide new OAuth credentials for me to update the app

Or I can provide instructions to add `localhost` as a temporary redirect URI for local testing.
