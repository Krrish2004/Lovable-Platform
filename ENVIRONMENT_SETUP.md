# Environment Setup Guide

## Required Environment Variables

Create a `.env` file in your project root with these configurations:

```bash
# Django Settings
SECRET_KEY=your-secret-key-here-generate-a-new-one
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database Configuration
DATABASE_URL=sqlite:///db.sqlite3
# For PostgreSQL production: postgresql://user:password@localhost:5432/lovable_db

# Redis Configuration (for WebSocket, caching, Celery)
REDIS_URL=redis://localhost:6379/0

# AI API Keys (REQUIRED for AI features to work)
OPENAI_API_KEY=your-openai-api-key-here
ANTHROPIC_API_KEY=your-anthropic-api-key-here

# Email Configuration
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# Social Authentication (Optional)
GITHUB_CLIENT_ID=your-github-oauth-client-id
GITHUB_CLIENT_SECRET=your-github-oauth-secret
GOOGLE_CLIENT_ID=your-google-oauth-client-id
GOOGLE_CLIENT_SECRET=your-google-oauth-secret

# Deployment & Cloud Services (Optional)
AWS_ACCESS_KEY_ID=your-aws-access-key
AWS_SECRET_ACCESS_KEY=your-aws-secret-key
AWS_STORAGE_BUCKET_NAME=your-s3-bucket

VERCEL_API_TOKEN=your-vercel-token
NETLIFY_API_TOKEN=your-netlify-token
HEROKU_API_KEY=your-heroku-api-key

# Payment Integration (Future)
STRIPE_PUBLIC_KEY=your-stripe-public-key
STRIPE_SECRET_KEY=your-stripe-secret-key

# Security & CORS
CORS_ALLOW_ALL_ORIGINS=True
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# File Storage
STATIC_ROOT=staticfiles
MEDIA_ROOT=media

# Celery (Background Tasks)
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

## Setup Steps

### 1. Create .env file
```bash
cp ENVIRONMENT_SETUP.md .env
# Then edit .env with your actual values
```

### 2. Install Redis (for WebSocket/Caching)
```bash
# Ubuntu/Debian
sudo apt install redis-server

# macOS
brew install redis

# Start Redis
redis-server
```

### 3. Get API Keys

#### OpenAI API Key
1. Go to https://platform.openai.com/
2. Create account and navigate to API keys
3. Generate new secret key
4. Add to .env: `OPENAI_API_KEY=sk-...`

#### Anthropic API Key (Optional)
1. Go to https://console.anthropic.com/
2. Create account and get API key
3. Add to .env: `ANTHROPIC_API_KEY=sk-ant-...`

### 4. Setup Email (Optional)
For Gmail:
1. Enable 2-factor authentication
2. Generate app password
3. Use app password in EMAIL_HOST_PASSWORD

### 5. Start Background Services
```bash
# Terminal 1: Redis
redis-server

# Terminal 2: Celery Worker
celery -A config worker -l info

# Terminal 3: Celery Beat (scheduled tasks)
celery -A config beat -l info

# Terminal 4: Django
python manage.py runserver
``` 