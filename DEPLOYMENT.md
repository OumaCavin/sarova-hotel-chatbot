# Sarova Hilltop Hotel Chatbot - Deployment Guide

## Author: Cavin Otieno

This guide covers deployment to various cloud platforms. Choose the one that best fits your needs.

---

## Quick Deploy Options

### 0. Cloudflare Workers (Primary)

**Best for**: edge performance, no cold starts, and a complete deployment with the interface
and the API served together from Cloudflare's network.

**Live deployment**: https://sarova-hotel-chatbot.cavin-otieno012.workers.dev

**Required repository secrets**:

| Secret | Value |
|--------|-------|
| `CLOUDFLARE_API_TOKEN` | Token with Workers Scripts, Workers KV and Workers Tail permissions |
| `CLOUDFLARE_ACCOUNT_ID` | Your Cloudflare account id |

**Deploy from GitHub Actions**

A push to `main` runs `.github/workflows/deploy-cloudflare.yml`, which provisions the Workers
KV namespace if it does not exist, publishes the Worker with the static assets and then checks
that the live deployment is healthy.

**Deploy from a workstation**

```bash
npm install --prefix worker
export CLOUDFLARE_API_TOKEN=your_token
export CLOUDFLARE_ACCOUNT_ID=your_account_id
bash worker/deploy.sh
```

**Local development**

```bash
npm install --prefix worker
npm run dev --prefix worker      # serves the Worker on http://127.0.0.1:8787
```

The Worker stores bookings, transactions, analytics and conversation history in the
`SAROVA_KV` namespace. Without the binding it falls back to in-memory state, so local
development and preview deployments still work.

**Note on programmatic access**: Cloudflare's browser integrity check is active on the
`workers.dev` zone and rejects a small number of automated user agents, including the
default `Python-urllib` agent, with `403 error code 1010`. Browsers and `curl` are not
affected. Disable the check in the Cloudflare dashboard if a client of yours is blocked, or
send a descriptive `User-Agent` header.

---

### 1. Render.com (Recommended for the Flask service)

**Best for**: Python/Flask applications, managed infrastructure, free tier available

**Dockerfile**: `Dockerfile.render`

1. **Create Render Account**: https://render.com
2. **Connect GitHub**: Connect your repository to Render
3. **Create Web Service**:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn --bind 0.0.0.0:$PORT --workers 2 --threads 4 scripts.02_03_flask_app:app`
4. **Add Environment Variables**:
   - `OPENAI_API_KEY`: Your OpenAI API key
5. **Deploy**: Push to main branch or trigger manual deploy

**GitHub Actions**: `.github/workflows/deploy-render.yml`

---

### 2. Railway.app

The Railway workflow installs the `@railway/cli` package and runs `railway up`.

**Best for**: Modern deployment, GitHub integration, automatic SSL

**Dockerfile**: `Dockerfile.railway`

1. **Create Railway Account**: https://railway.app
2. **Connect GitHub**: Connect your repository
3. **Configure Service**:
   - Use `railway.json` for configuration
   - Dockerfile: `Dockerfile.railway`
4. **Add Environment Variables**:
   - `OPENAI_API_KEY`: Your OpenAI API key
5. **Deploy**: Railway auto-deploys on push

**GitHub Actions**: `.github/workflows/deploy-railway.yml`

---

### 3. Fly.io

**Best for**: Edge deployment, low latency, global infrastructure

**Dockerfile**: `Dockerfile.fly`
**Config**: `fly.toml`

1. **Create Fly.io Account**: https://fly.io
2. **Install Fly CLI**:
   ```bash
   curl -L https://fly.io/install.sh | sh
   flyctl auth login
   ```
3. **Launch App**:
   ```bash
   fly launch --no-deploy
   fly secrets set OPENAI_API_KEY=your_key
   fly deploy
   ```
4. **Add GitHub Actions** secrets:
   - `FLY_API_TOKEN`: Run `flyctl auth token`

**GitHub Actions**: `.github/workflows/deploy-fly.yml`

---

### 4. Hugging Face Spaces

**Best for**: ML-focused deployments, free hosting, quick demos

**Dockerfile**: `Dockerfile.huggingface`

1. **Create HF Account**: https://huggingface.co
2. **Create Space**: Dashboard → New Space → Select "Docker" template
3. **Configure Space**:
   - SDK: Docker
   - Hardware: CPU
4. **Use Streamlit App**:
   - The `.streamlit/` folder contains a standalone demo
   - No backend required for basic demo
5. **Deploy**: Clone space, copy files, push

**GitHub Actions**: `.github/workflows/deploy-huggingface.yml`

---

### 5. Streamlit Community Cloud (Alternative Demo)

**Best for**: Quick demos, no backend required

**Dockerfile**: `Dockerfile.streamlit`

1. **Create Streamlit Account**: https://streamlit.io
2. **Share**: Use Streamlit Cloud to share `.streamlit/app.py`
3. **Demo Mode**: The Streamlit app works without OpenAI API

---

### 6. Docker + Any Cloud Provider

**Dockerfile**: `Dockerfile` (main multi-stage build)

1. **Build Image**:
   ```bash
   docker build -t sarova-chatbot .
   docker tag sarova-chatbot your-registry/sarova-chatbot:latest
   docker push your-registry/sarova-chatbot:latest
   ```

2. **Deploy with Docker Compose**:
   ```bash
   docker-compose up -d
   ```

3. **Deploy to Kubernetes**:
   ```yaml
   apiVersion: apps/v1
   kind: Deployment
   metadata:
     name: sarova-chatbot
   spec:
     replicas: 2
     template:
       spec:
         containers:
         - name: chatbot
           image: your-registry/sarova-chatbot:latest
           ports:
           - containerPort: 5000
           env:
           - name: OPENAI_API_KEY
             valueFrom:
               secretKeyRef:
                 name: chatbot-secrets
                 key: openai-api-key
   ```

---

## Environment Variables

Required for all deployments:

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | Your OpenAI API key | Yes |
| `SECRET_KEY` | Flask secret key | No (auto-generated) |
| `FLASK_DEBUG` | Enable debug mode | No |
| `PORT` | Server port | No (default: 5000) |

---

## GitHub Actions Secrets

| Secret | Used by | Purpose |
|--------|---------|---------|
| `CLOUDFLARE_API_TOKEN` | deploy-cloudflare.yml | Cloudflare Workers and KV access |
| `CLOUDFLARE_ACCOUNT_ID` | deploy-cloudflare.yml | Cloudflare account id |
| `RENDER_DEPLOY_HOOK_URL` | deploy-render.yml | Triggers the Render deployment |
| `RENDER_SERVICE_ID` | deploy-render.yml | Render service id |
| `RENDER_API_KEY` | deploy-render.yml | Render API key |
| `RAILWAY_TOKEN` | deploy-railway.yml | Railway API token |
| `FLY_API_TOKEN` | deploy-fly.yml | Fly.io API token |
| `HF_TOKEN` | deploy-huggingface.yml | Hugging Face write token |
| `DOCKER_USERNAME` | ci.yml | Docker Hub account |
| `DOCKER_PASSWORD` | ci.yml | Docker Hub token |
| `OPENAI_API_KEY` | optional | Live model answers instead of the knowledge base |

Add these secrets to your GitHub repository:

| Secret Name | Description |
|------------|-------------|
| `RENDER_SERVICE_ID` | Render service ID |
| `RENDER_API_KEY` | Render API key |
| `RENDER_DEPLOY_HOOK_URL` | Render deploy hook URL |
| `RAILWAY_TOKEN` | Railway token |
| `FLY_API_TOKEN` | Fly.io API token |
| `HF_TOKEN` | Hugging Face token |
| `HF_SPACE_NAME` | Hugging Face space name |
| `OPENAI_API_KEY` | OpenAI API key |

---

## Post-Deployment Checklist

- [ ] Verify health endpoint (`/health`)
- [ ] Test chatbot functionality
- [ ] Check rate limiting
- [ ] Verify file uploads work
- [ ] Monitor error logs
- [ ] Set up alerts

---

## Troubleshooting

### Application Won't Start
- Check logs: `docker logs <container_id>`
- Verify environment variables are set
- Check port availability

### Rate Limiting Issues
- Reduce rate limits in `flask_app.py`
- Use Redis for distributed rate limiting

### File Upload Issues
- Check `uploads/` directory permissions
- Verify file size limits
- Ensure allowed file types

---

## Support

For deployment issues, check:
1. Platform-specific documentation
2. GitHub Actions logs
3. Application error logs

---

*Karibu Sana!*
