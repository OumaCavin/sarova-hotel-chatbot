# PythonAnywhere Deployment Guide

## Sarova Hilltop Hotel Chatbot - Backend Deployment

This guide provides step-by-step instructions for deploying the Flask backend on PythonAnywhere.

---

## Prerequisites

- PythonAnywhere account (Free tier available)
- GitHub repository with your code
- OpenAI API key

---

## Step 1: Set Up PythonAnywhere

### 1.1 Create a PythonAnywhere Account

1. Go to [pythonanywhere.com](https://www.pythonanywhere.com)
2. Click "Sign up" and create a free account
3. Verify your email

### 1.2 Access the Console

1. Log in to PythonAnywhere
2. Click on "Bash" to open a terminal

---

## Step 2: Clone Your Repository

### 2.1 Generate a GitHub Personal Access Token (if not already done)

1. Go to GitHub Settings → Developer settings → Personal access tokens
2. Click "Generate new token (classic)"
3. Select scopes: `repo` (full control)
4. Copy the token

### 2.2 Clone the Repository

```bash
# Navigate to your home directory
cd ~

# Clone using the token
git clone https://ghp_YOUR_TOKEN@github.com/OumaCavin/sarova-hotel-chatbot.git

# Enter the project directory
cd sarova-hotel-chatbot
```

---

## Step 3: Create Virtual Environment

### 3.1 Create a Virtual Environment with Python 3.10

```bash
# Create virtual environment with Python 3.10
mkvirtualenv --python=/usr/bin/python3.10 sarova-chatbot

# Activate it (should auto-activate)
workon sarova-chatbot
```

### 3.2 Install Dependencies

```bash
cd ~/sarova-hotel-chatbot
pip install --upgrade pip
pip install -r requirements.txt
```

### 3.3 Verify Installation

```bash
python -c "import flask; print('Flask installed:', flask.__version__)"
python -c "import openai; print('OpenAI installed')"
```

---

## Step 4: Configure Environment Variables

### 4.1 Create a .env File

```bash
cd ~/sarova-hotel-chatbot
nano .env
```

Add the following content:

```env
FLASK_ENV=production
SECRET_KEY=your-secret-key-here
OPENAI_API_KEY=your-openai-api-key-here
TWILIO_ACCOUNT_SID=your-twilio-sid
TWILIO_AUTH_TOKEN=your-twilio-token
TWILIO_PHONE_NUMBER=+1234567890
DATABASE_PATH=/home/yourusername/sarova-hotel-chatbot/data/chatbot.db
```

Save with `Ctrl+O` and exit with `Ctrl+X`

### 4.2 Load Environment Variables

```bash
export FLASK_ENV=production
export SECRET_KEY=your-secret-key-here
export OPENAI_API_KEY=your-openai-api-key-here
```

---

## Step 5: Create Data Directory

```bash
mkdir -p ~/sarova-hotel-chatbot/data
```

---

## Step 6: Configure Web App

### 6.1 Open Web App Configuration

1. Click on the "Web" tab in PythonAnywhere
2. Click "Add a new web app"
3. Choose "Manual configuration"
4. Select Python 3.10
5. Click "Next"

### 6.2 Configure WSGI File

Click on the WSGI file link to edit it:

```bash
# File: /var/www/yourusername_pythonanywhere_com_wsgi.py

import sys
import os

# Add project to path
path = '/home/yourusername/sarova-hotel-chatbot'
if path not in sys.path:
    sys.path.insert(0, path)

# Set environment variables
os.environ['FLASK_ENV'] = 'production'
os.environ['SECRET_KEY'] = 'your-secret-key-here'
os.environ['OPENAI_API_KEY'] = 'your-openai-api-key-here'
os.environ['DATABASE_PATH'] = '/home/yourusername/sarova-hotel-chatbot/data/chatbot.db'

# Import Flask app
from scripts.02_03_flask_app import app as application
```

### 6.3 Configure Static Files

In the Web tab, add:

| URL | Directory |
|-----|-----------|
| /static/ | /home/yourusername/sarova-hotel-chatbot/static |

---

## Step 7: Configure Code Editor (Optional)

1. Go to the "Files" tab
2. Navigate to `sarova-hotel-chatbot`
3. Right-click on any file to edit

---

## Step 8: Test Your Deployment

### 8.1 Reload the Web App

1. Go to the "Web" tab
2. Click "Reload" button for your app

### 8.2 Check the Logs

1. Click on "Web" tab
2. Click "View logs"
3. Check `error.log` for any issues

### 8.3 Access Your App

Visit: `https://yourusername.pythonanywhere.com`

---

## Step 9: Troubleshooting

### Common Issues

#### 1. Import Errors

**Problem**: `ModuleNotFoundError: No module named 'scripts'`

**Solution**: Ensure the sys.path modification is in the WSGI file:

```python
path = '/home/yourusername/sarova-hotel-chatbot'
if path not in sys.path:
    sys.path.insert(0, path)
```

#### 2. Virtual Environment Issues

**Problem**: Wrong Python version

**Solution**: Recreate virtual environment with Python 3.10:

```bash
rmvirtualenv sarova-chatbot
mkvirtualenv --python=/usr/bin/python3.10 sarova-chatbot
pip install -r requirements.txt
```

#### 3. Permission Denied

**Problem**: Cannot write to database

**Solution**: Set correct permissions:

```bash
chmod 755 ~/sarova-hotel-chatbot/data
chmod 644 ~/sarova-hotel-chatbot/data/chatbot.db
```

#### 4. API Key Not Loading

**Problem**: Environment variables not set

**Solution**: Set variables in WSGI file before importing Flask:

```python
os.environ['OPENAI_API_KEY'] = 'your-key'
```

---

## Step 10: Updating Your Deployment

### 10.1 Pull Latest Changes

```bash
cd ~/sarova-hotel-chatbot
git pull origin main
```

### 10.2 Update Dependencies (if requirements changed)

```bash
workon sarova-chatbot
pip install -r requirements.txt
```

### 10.3 Reload the Web App

Go to Web tab and click "Reload"

---

## Step 11: Free Tier Limitations

PythonAnywhere free tier has these limitations:

- **Web app**: Limited to one web app at ausername.pythonanywhere.com
- **CPU**: Limited to 100 seconds per day
- **No custom domain** (requires paid plan)
- **No HTTPS on custom domains** (free tier only)
- **Background tasks**: Limited

For production use, consider upgrading to a paid plan or using alternative platforms.

---

## Alternative: Using a Startup File

Create a startup script for easier management:

```bash
nano ~/start_sarova.sh
```

Add:

```bash
#!/bin/bash
cd ~/sarova-hotel-chatbot
source ~/.virtualenvs/sarova-chatbot/bin/activate
export FLASK_ENV=production
export SECRET_KEY=your-secret-key
export OPENAI_API_KEY=your-api-key
echo "Sarova Chatbot environment ready!"
```

Make executable:

```bash
chmod +x ~/start_sarova.sh
```

---

## Security Best Practices

1. **Never commit `.env` to GitHub**
2. **Use strong SECRET_KEY values**
3. **Enable HTTPS** (available on paid plans)
4. **Set up rate limiting** (already implemented)
5. **Monitor logs** regularly

---

## Support

- PythonAnywhere Help: https://help.pythonanywhere.com/
- Flask Documentation: https://flask.palletsprojects.com/
- Project Issues: https://github.com/OumaCavin/sarova-hotel-chatbot/issues

---

## Quick Reference

| Command | Description |
|---------|-------------|
| `workon sarova-chatbot` | Activate virtual environment |
| `deactivate` | Exit virtual environment |
| `git pull origin main` | Update code |
| `python scripts/02_03_flask_app.py` | Run Flask app locally |
| Reload web app | Apply changes to live site |

---

**Author**: Cavin Otieno
**Last Updated**: 2024
