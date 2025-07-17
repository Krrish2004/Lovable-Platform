# Getting Started - Lovable.dev Clone

## 🚀 Quick Start Guide

This guide will help you set up the development environment and start building the Lovable.dev clone.

## 📋 Prerequisites

### Required Software
- Python 3.11+
- Node.js 18+
- Docker & Docker Compose
- PostgreSQL 15+
- Redis 7+
- Git

### API Keys Needed
- OpenAI API key
- Anthropic Claude API key (optional)
- GitHub OAuth app credentials
- Stripe API keys (for payments)

## 🏗️ Initial Setup

### 1. Clone and Setup Project

```bash
# Clone the repository
git clone <repository-url>
cd lovable-clone

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements/development.txt

# Create environment file
cp .env.example .env
# Edit .env with your configuration
```

### 2. Environment Configuration

```bash
# .env file template
DEBUG=1
SECRET_KEY=your-secret-key-here
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/lovable_dev
REDIS_URL=redis://localhost:6379/0

# AI API Keys
OPENAI_API_KEY=your-openai-key
ANTHROPIC_API_KEY=your-anthropic-key

# GitHub OAuth
GITHUB_CLIENT_ID=your-github-client-id
GITHUB_CLIENT_SECRET=your-github-secret

# Stripe (for payments)
STRIPE_PUBLIC_KEY=your-stripe-public-key
STRIPE_SECRET_KEY=your-stripe-secret-key
```

### 3. Database Setup

```bash
# Using Docker (recommended)
docker-compose up -d db redis

# Or install locally
# PostgreSQL and Redis installation varies by OS

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Load initial data
python manage.py loaddata fixtures/initial_data.json
```

### 4. Start Development Servers

```bash
# Start Django development server
python manage.py runserver

# In another terminal, start Celery worker
celery -A config worker -l info

# In another terminal, start Celery beat
celery -A config beat -l info

# Frontend development (when ready)
cd frontend/
npm install
npm start
```

## 🔧 Development Workflow

### Project Structure Understanding

```
lovable_clone/
├── config/                 # Django configuration
│   ├── settings/          # Environment-specific settings
│   ├── urls.py           # Main URL routing
│   ├── wsgi.py           # WSGI config for production
│   └── asgi.py           # ASGI config for WebSockets
├── apps/                  # Django applications
│   ├── users/            # User management
│   ├── projects/         # Project management
│   ├── ai_engine/        # AI code generation
│   ├── collaboration/    # Real-time features
│   ├── deployment/       # Deployment management
│   └── common/           # Shared utilities
├── docs/                 # Documentation
├── requirements/         # Python dependencies
├── static/              # Static files
├── media/               # User uploads
└── tests/               # Test files
```

### Development Commands

```bash
# Run tests
pytest

# Run linting
black .
flake8 .
pylint apps/

# Create new Django app
python manage.py startapp <app_name> apps/<app_name>

# Create migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Collect static files
python manage.py collectstatic

# Create admin user
python manage.py createsuperuser
```

## 🧪 Testing

### Running Tests

```bash
# Run all tests
pytest

# Run specific app tests
pytest apps/ai_engine/tests/

# Run with coverage
pytest --cov=apps/ --cov-report=html

# Run specific test
pytest apps/projects/tests/test_models.py::TestProjectModel
```

### Test Structure

```
apps/
├── ai_engine/
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_models.py
│   │   ├── test_views.py
│   │   ├── test_services.py
│   │   └── test_tasks.py
```

## 🐳 Docker Development

### Using Docker Compose

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f web

# Run migrations in container
docker-compose exec web python manage.py migrate

# Access shell in container
docker-compose exec web python manage.py shell

# Stop all services
docker-compose down
```

### Rebuilding Containers

```bash
# Rebuild and start
docker-compose up --build

# Rebuild specific service
docker-compose build web
docker-compose up web
```

## 🔍 Debugging

### Django Debug Toolbar

```python
# Already configured in development settings
# Access at http://localhost:8000 with DEBUG=True
```

### Logging Configuration

```python
# Check logs
tail -f logs/django.log

# View Celery logs
docker-compose logs -f celery
```

### Common Issues

1. **Database Connection Error**
   ```bash
   # Check if PostgreSQL is running
   docker-compose ps
   # Restart database
   docker-compose restart db
   ```

2. **Redis Connection Error**
   ```bash
   # Check Redis status
   docker-compose logs redis
   # Restart Redis
   docker-compose restart redis
   ```

3. **Import Errors**
   ```bash
   # Ensure virtual environment is activated
   which python
   # Reinstall dependencies
   pip install -r requirements/development.txt
   ```

## 📚 Next Steps

### Phase 1 Implementation Checklist

1. **Set up Django project structure** ✅
2. **Configure user authentication**
   - Extend User model
   - Add JWT authentication
   - Configure OAuth

3. **Create project management models**
   - Project model
   - ProjectFile model
   - ProjectCollaborator model

4. **Build REST API**
   - Project ViewSets
   - File management endpoints
   - Authentication endpoints

5. **Set up testing infrastructure**
   - Configure pytest
   - Write unit tests
   - Set up CI pipeline

### Learning Resources

- [Django Documentation](https://docs.djangoproject.com/)
- [Django REST Framework](https://www.django-rest-framework.org/)
- [Celery Documentation](https://docs.celeryq.dev/)
- [Django Channels](https://channels.readthedocs.io/)
- [OpenAI API Documentation](https://platform.openai.com/docs)

### Architecture Documents

Refer to the following documents for detailed technical specifications:

- `docs/architecture/01_high_level_architecture.md`
- `docs/architecture/02_low_level_technical_specs.md`
- `docs/architecture/03_project_management_and_database.md`
- `docs/architecture/04_realtime_collaboration.md`
- `docs/architecture/05_deployment_and_devops.md`
- `docs/project_roadmap/implementation_phases.md`

## 🤝 Contributing

1. Follow the implementation phases outlined in the roadmap
2. Write tests for all new features
3. Follow Django coding standards
4. Update documentation for new features
5. Submit pull requests for review

## 📞 Support

- Check the documentation in `/docs/`
- Review implementation phases for guidance
- Follow the established patterns in existing code
- Refer to Django best practices

Happy coding! 🚀 