# Google OAuth 2.0 & Gmail API Configuration Guide

MailMind uses the official Google Gmail API with **read-only** access (`https://www.googleapis.com/auth/gmail.readonly`). It never asks for your Gmail password and never deletes, modifies, or sends emails.

## 1. Create a Google Cloud Project & Enable Gmail API

1. Sign in to [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project (e.g., `MailMind-Local`).
3. Open **APIs & Services → Library**, search for **Gmail API**, and click **Enable**.

## 2. Configure OAuth Consent Screen

1. Go to **APIs & Services → OAuth consent screen**.
2. Choose **External** (for personal `@gmail.com` accounts) and click **Create**.
3. Fill in:
   - **App name:** `MailMind`
   - **User support email:** your Gmail address
   - **Developer contact email:** your Gmail address
4. Under **Scopes**, add:
   - `https://www.googleapis.com/auth/gmail.readonly`
   - `openid`
   - `https://www.googleapis.com/auth/userinfo.email`
5. Under **Test users**, add every Gmail address you intend to connect during development.

> **Important Note on Testing Mode:** While an OAuth app is in Google's **Testing** publishing status, only listed Test Users can sign in, and issued refresh tokens expire after **7 days**. When that happens, MailMind marks the account `reauth_required` and prompts you to reconnect cleanly.

## 3. Create OAuth 2.0 Web Client Credentials

1. Go to **APIs & Services → Credentials → Create Credentials → OAuth client ID**.
2. Application type: **Web application**.
3. Name: `MailMind Web Client`.
4. **Authorized JavaScript origins:**
   - `http://localhost:5173`
   - `http://127.0.0.1:5173`
5. **Authorized redirect URIs:**
   - `http://localhost:8000/api/v1/auth/gmail/callback`
6. Copy the generated **Client ID** and **Client Secret** into your local `.env` file:

```dotenv
GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-client-secret
GOOGLE_REDIRECT_URI=http://localhost:8000/api/v1/auth/gmail/callback
```

Never commit `.env` or downloaded `client_secret_*.json` files to Git.

