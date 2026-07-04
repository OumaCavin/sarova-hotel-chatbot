# Flask Backend Deployment Guide for Sarova Hilltop Hotel Chatbot

## Author: Cavin Otieno

This guide will help you deploy the Flask backend to a hosting platform. Your project already has all the necessary configurations ready.

---

## Recommended Platform: Render.com

**Why Render?**
- Free tier available
- GitHub integration (auto-deploys)
- Already configured with `render.yaml`
- No CLI required for basic setup

---

## Quick Deploy Steps (Render.com)

### Step 1: Create Render Account

1. Visit **https://render.com**
2. Sign up with GitHub (recommended)
3. Connect your repository: `https://github.com/OumaCavin/sarova-hotel-chatbot`

### Step 2: Create Web Service

1. In Render Dashboard, click **"New +"** → **"Web Service"**
2. Connect your GitHub repository
3. Configure the service:

| Setting | Value |
|---------|-------|
| **Name** | `sarova-chatbot` |
| **Region** | Singapore (closest to Kenya) |
| **Branch** | `main` |
| **Root Directory** | (leave empty) |
| **Runtime** | `Python 3` |
| **Build Command** | `pip install -r requirements.txt` |
| **Start Command** | `gunicorn scripts.02_03_flask_app:app --bind 0.0.0.0:$PORT --workers 2 --threads 4` |

### Step 3: Add Environment Variables

Click **"Environment"** tab and add:

| Key | Value | Notes |
|-----|-------|-------|
| `OPENAI_API_KEY` | `sk-...` | Get from https://platform.openai.com/api-keys |
| `FLASK_ENV` | `production` | |
| `SECRET_KEY` | (auto-generate) | Click "Generate" |
| `PORT` | `10000` | |

### Step 4: Deploy

Click **"Create Web Service"**. The deployment will start automatically.

**Wait 3-5 minutes** for the first deployment to complete.

### Step 5: Verify Deployment

Once deployed, your backend will be available at:
```
https://sarova-chatbot.onrender.com
```

Test the health endpoint:
```
https://sarova-chatbot.onrender.com/health
```

You should see:
```json
{
  "status": "healthy",
  "hotel": "Sarova Hilltop Hotel",
  "services": {
    "openai": "configured",
    "rate_limiting": "enabled",
    "notifications": "enabled",
    "analytics": "enabled",
    "booking": "enabled"
  }
}
```

---

## Alternative: Railway.app

### Quick Deploy Steps

1. Visit **https://railway.app**
2. Sign up with GitHub
3. Click **"New Project"** → **"Deploy from GitHub repo"**
4. Select `sarova-hotel-chatbot`
5. Railway will auto-detect the `railway.json` configuration
6. Add environment variables:
   - `OPENAI_API_KEY`: Your OpenAI API key
7. Deploy will start automatically

**Backend URL**: `https://sarova-hotel-chatbot.up.railway.app`

---

## Alternative: Fly.io

### Quick Deploy Steps

1. Install Fly CLI:
   ```bash
   curl -L https://fly.io/install.sh | sh
   ```

2. Authenticate:
   ```bash
   flyctl auth login
   ```

3. Launch app:
   ```bash
   cd /workspace/sarova-hotel-chatbot
   fly launch --no-deploy
   ```

4. Set secrets:
   ```bash
   flyctl secrets set OPENAI_API_KEY=sk-your-key
   ```

5. Deploy:
   ```bash
   flyctl deploy
   ```

**Backend URL**: `https://sarova-chatbot.fly.dev`

---

## Update Demo Frontend

Once your backend is deployed, update the frontend to connect to it:

1. Open `demo/chat.html`
2. Find this line near the top:
   ```javascript
   const LIVE_BACKEND_URL = ''; // Set your deployed backend URL here
   ```
3. Replace with your backend URL:
   ```javascript
   const LIVE_BACKEND_URL = 'https://sarova-chatbot.onrender.com'; // or your URL
   ```

4. Do the same for `demo/analytics.html`

5. Commit and push:
   ```bash
   cd /workspace/sarova-hotel-chatbot
   git add .
   git commit -m "feat(config): connect demo to production backend"
   git push origin main
   ```

6. The published demo site runs in Demo Mode until you update the LIVE_BACKEND_URL in `demo/chat.html` and `demo/analytics.html`.

---

## API Endpoints Reference

Your deployed backend provides:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/chatbot` | POST | Send message to chatbot |
| `/history` | GET | Get conversation history |
| `/history/clear` | POST | Clear conversation history |
| `/analytics/data` | GET | Get analytics dashboard data |
| `/api/rooms` | GET | Get available room types |
| `/api/availability` | POST | Check room availability |
| `/api/bookings` | POST | Create a booking |
| `/api/bookings/<id>` | GET | Get booking details |
| `/api/bookings/<id>/cancel` | POST | Cancel a booking |

---

## Troubleshooting

### Deployment Fails

1. Check Build Logs in platform dashboard
2. Common issues:
   - Missing `OPENAI_API_KEY` environment variable
   - Port configuration incorrect
   - Build command failed

### Application Won't Start

1. Check Runtime Logs
2. Verify all environment variables are set
3. Test locally first:
   ```bash
   cd /workspace/sarova-hotel-chatbot
   pip install -r requirements.txt
   export OPENAI_API_KEY=sk-your-key
   python scripts/02_03_flask_app.py
   ```

### Rate Limiting Issues

- Default: 30 requests/minute per user
- Modify in `scripts/02_03_flask_app.py` if needed

### File Upload Not Working

- Check that `uploads/` directory exists
- Verify file size limits (max 5MB)
- Ensure allowed file types

---

## GitHub Actions (Automated Deployment)

For automated deployment, add these secrets to your GitHub repository:

### For Render:
1. Go to GitHub → Repository → **Settings** → **Secrets**
2. Add:
   - `RENDER_DEPLOY_HOOK_URL`: Get from Render Dashboard → Web Service → Deploy Hooks

### For Railway:
1. Go to Railway Dashboard → Project → Settings → Tokens
2. Create new token
3. Add to GitHub Secrets:
   - `RAILWAY_TOKEN`: Your railway token

### For Fly.io:
```bash
flyctl auth token
```
Copy the token and add to GitHub Secrets:
- `FLY_API_TOKEN`: Your Fly.io token

---

## Support

For deployment issues:
1. Check platform-specific documentation
2. Review GitHub Actions logs
3. Check application error logs in platform dashboard

---

## Next Steps

1. Deploy backend to Render (easiest)
2. Update `LIVE_BACKEND_URL` in demo files
3. Test chatbot with real AI responses
4. Set up custom domain (optional)
5. Configure Twilio for WhatsApp notifications (requires Twilio account)

---

*Karibu Sana! - Welcome!*
