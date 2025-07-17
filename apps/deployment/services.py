"""
Deployment services for infrastructure management.
"""

import os
import uuid
import subprocess
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any

from django.conf import settings
from django.utils import timezone
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

from .models import (
    Environment, DeploymentConfig, Deployment, BuildCache,
    MonitoringAlert, DeploymentHook, DeploymentLog
)
from apps.projects.models import Project, ProjectFile


class DeploymentFrameworkDetector:
    """
    Automatically detect project framework and configuration.
    """
    
    FRAMEWORK_PATTERNS = {
        'react': ['package.json', 'src/App.js', 'src/App.tsx', 'public/index.html'],
        'vue': ['package.json', 'src/App.vue', 'vue.config.js'],
        'angular': ['package.json', 'angular.json', 'src/app/app.module.ts'],
        'nextjs': ['package.json', 'next.config.js', 'pages/', 'app/'],
        'nuxt': ['package.json', 'nuxt.config.js', 'pages/'],
        'svelte': ['package.json', 'svelte.config.js', 'src/App.svelte'],
        'django': ['manage.py', 'requirements.txt', 'settings.py'],
        'flask': ['app.py', 'requirements.txt', 'templates/'],
        'fastapi': ['main.py', 'requirements.txt', 'app/'],
        'express': ['package.json', 'server.js', 'app.js'],
        'static': ['index.html', 'css/', 'js/'],
    }
    
    BUILD_COMMANDS = {
        'react': 'npm run build',
        'vue': 'npm run build',
        'angular': 'ng build --prod',
        'nextjs': 'npm run build',
        'nuxt': 'npm run generate',
        'svelte': 'npm run build',
        'django': 'python manage.py collectstatic --noinput',
        'flask': 'pip install -r requirements.txt',
        'fastapi': 'pip install -r requirements.txt',
        'express': 'npm install',
        'static': 'echo "No build required"',
    }
    
    START_COMMANDS = {
        'react': 'serve -s build',
        'vue': 'serve -s dist',
        'angular': 'serve -s dist',
        'nextjs': 'npm start',
        'nuxt': 'npm start',
        'svelte': 'serve -s public',
        'django': 'python manage.py runserver 0.0.0.0:8000',
        'flask': 'python app.py',
        'fastapi': 'uvicorn main:app --host 0.0.0.0 --port 8000',
        'express': 'node server.js',
        'static': 'serve -s .',
    }
    
    @classmethod
    def detect_framework(cls, project: Project) -> str:
        """Detect project framework based on files."""
        project_files = set(project.files.values_list('path', flat=True))
        
        for framework, patterns in cls.FRAMEWORK_PATTERNS.items():
            matches = sum(1 for pattern in patterns if any(pattern in path for path in project_files))
            if matches >= len(patterns) // 2:  # At least half the patterns match
                return framework
        
        return 'static'  # Default fallback
    
    @classmethod
    def get_build_config(cls, framework: str) -> Dict[str, str]:
        """Get build configuration for framework."""
        return {
            'build_command': cls.BUILD_COMMANDS.get(framework, 'echo "No build required"'),
            'start_command': cls.START_COMMANDS.get(framework, 'serve -s .'),
            'install_command': 'npm install' if framework in ['react', 'vue', 'angular', 'nextjs', 'nuxt', 'svelte', 'express'] else 'pip install -r requirements.txt',
        }


class ContainerService:
    """
    Service for managing Docker containers and images.
    """
    
    def __init__(self):
        self.registry_url = getattr(settings, 'DOCKER_REGISTRY_URL', 'registry.lovable.dev')
    
    def generate_dockerfile(self, project: Project, framework: str) -> str:
        """Generate Dockerfile for project."""
        templates = {
            'react': self._generate_react_dockerfile(),
            'vue': self._generate_vue_dockerfile(),
            'angular': self._generate_angular_dockerfile(),
            'nextjs': self._generate_nextjs_dockerfile(),
            'django': self._generate_django_dockerfile(),
            'flask': self._generate_flask_dockerfile(),
            'fastapi': self._generate_fastapi_dockerfile(),
            'express': self._generate_express_dockerfile(),
            'static': self._generate_static_dockerfile(),
        }
        
        return templates.get(framework, templates['static'])
    
    def _generate_react_dockerfile(self) -> str:
        """Generate Dockerfile for React app."""
        return """# Build stage
FROM node:18-alpine AS builder

WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production

COPY . .
RUN npm run build

# Production stage
FROM nginx:alpine

COPY --from=builder /app/build /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
"""
    
    def _generate_django_dockerfile(self) -> str:
        """Generate Dockerfile for Django app."""
        return """FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    build-essential \\
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Collect static files
RUN python manage.py collectstatic --noinput

# Create non-root user
RUN adduser --disabled-password --gecos '' appuser
RUN chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "config.wsgi:application"]
"""
    
    def _generate_static_dockerfile(self) -> str:
        """Generate Dockerfile for static site."""
        return """FROM nginx:alpine

COPY . /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
"""
    
    def _generate_vue_dockerfile(self) -> str:
        """Generate Dockerfile for Vue app."""
        return """# Build stage
FROM node:18-alpine AS builder

WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production

COPY . .
RUN npm run build

# Production stage
FROM nginx:alpine

COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
"""
    
    def _generate_angular_dockerfile(self) -> str:
        """Generate Dockerfile for Angular app."""
        return """# Build stage
FROM node:18-alpine AS builder

WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production

COPY . .
RUN npm run build

# Production stage
FROM nginx:alpine

COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
"""
    
    def _generate_nextjs_dockerfile(self) -> str:
        """Generate Dockerfile for Next.js app."""
        return """FROM node:18-alpine

WORKDIR /app

# Install dependencies
COPY package*.json ./
RUN npm ci --only=production

# Copy source code
COPY . .

# Build application
RUN npm run build

# Create non-root user
RUN addgroup -g 1001 -S nodejs
RUN adduser -S nextjs -u 1001

# Set permissions
RUN chown -R nextjs:nodejs /app
USER nextjs

EXPOSE 3000

CMD ["npm", "start"]
"""
    
    def _generate_flask_dockerfile(self) -> str:
        """Generate Dockerfile for Flask app."""
        return """FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN adduser --disabled-password --gecos '' appuser
RUN chown -R appuser:appuser /app
USER appuser

EXPOSE 5000

CMD ["python", "app.py"]
"""
    
    def _generate_fastapi_dockerfile(self) -> str:
        """Generate Dockerfile for FastAPI app."""
        return """FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN adduser --disabled-password --gecos '' appuser
RUN chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
"""
    
    def _generate_express_dockerfile(self) -> str:
        """Generate Dockerfile for Express app."""
        return """FROM node:18-alpine

WORKDIR /app

# Install dependencies
COPY package*.json ./
RUN npm ci --only=production

# Copy source code
COPY . .

# Create non-root user
RUN addgroup -g 1001 -S nodejs
RUN adduser -S expressjs -u 1001

# Set permissions
RUN chown -R expressjs:nodejs /app
USER expressjs

EXPOSE 3000

CMD ["npm", "start"]
"""
    
    def build_image(self, project: Project, deployment: Deployment) -> bool:
        """Build Docker image for project."""
        try:
            # Create temporary directory for build
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                
                # Write project files to temp directory
                self._write_project_files(project, temp_path)
                
                # Generate Dockerfile if not exists
                dockerfile_path = temp_path / 'Dockerfile'
                if not dockerfile_path.exists():
                    framework = DeploymentFrameworkDetector.detect_framework(project)
                    dockerfile_content = self.generate_dockerfile(project, framework)
                    dockerfile_path.write_text(dockerfile_content)
                
                # Build Docker image
                image_tag = f"{self.registry_url}/{project.slug}:{deployment.git_commit_hash[:8]}"
                
                result = subprocess.run([
                    'docker', 'build',
                    '-t', image_tag,
                    str(temp_path)
                ], capture_output=True, text=True)
                
                if result.returncode == 0:
                    deployment.metadata['docker_image'] = image_tag
                    deployment.save(update_fields=['metadata'])
                    return True
                else:
                    deployment.error_message = result.stderr
                    deployment.save(update_fields=['error_message'])
                    return False
                    
        except Exception as e:
            deployment.error_message = str(e)
            deployment.save(update_fields=['error_message'])
            return False
    
    def _write_project_files(self, project: Project, temp_path: Path):
        """Write project files to temporary directory."""
        for file in project.files.all():
            file_path = temp_path / file.path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(file.content or '')


class CloudDeploymentService:
    """
    Service for deploying to various cloud providers.
    """
    
    def __init__(self, deployment_config: DeploymentConfig):
        self.config = deployment_config
        self.provider = deployment_config.cloud_provider
    
    def deploy(self, deployment: Deployment) -> bool:
        """Deploy application to cloud provider."""
        deployment.mark_as_building()
        
        try:
            if self.provider == 'aws':
                return self._deploy_to_aws(deployment)
            elif self.provider == 'vercel':
                return self._deploy_to_vercel(deployment)
            elif self.provider == 'netlify':
                return self._deploy_to_netlify(deployment)
            elif self.provider == 'heroku':
                return self._deploy_to_heroku(deployment)
            else:
                return self._deploy_generic(deployment)
                
        except Exception as e:
            deployment.mark_as_failed(str(e))
            return False
    
    def _deploy_to_vercel(self, deployment: Deployment) -> bool:
        """Deploy to Vercel."""
        # Simulate Vercel deployment
        import time
        time.sleep(2)  # Simulate build time
        
        deploy_url = f"https://{deployment.environment.project.slug}-{deployment.deployment_id[:8]}.vercel.app"
        deployment.mark_as_success(deploy_url)
        return True
    
    def _deploy_to_netlify(self, deployment: Deployment) -> bool:
        """Deploy to Netlify."""
        # Simulate Netlify deployment
        import time
        time.sleep(2)  # Simulate build time
        
        deploy_url = f"https://{deployment.deployment_id[:8]}--{deployment.environment.project.slug}.netlify.app"
        deployment.mark_as_success(deploy_url)
        return True
    
    def _deploy_to_aws(self, deployment: Deployment) -> bool:
        """Deploy to AWS."""
        # Simulate AWS deployment (would use boto3 in production)
        import time
        time.sleep(3)  # Simulate longer build time
        
        deploy_url = f"https://{deployment.environment.project.slug}.{self.config.region}.amazonaws.com"
        deployment.mark_as_success(deploy_url)
        return True
    
    def _deploy_to_heroku(self, deployment: Deployment) -> bool:
        """Deploy to Heroku."""
        # Simulate Heroku deployment
        import time
        time.sleep(3)  # Simulate build time
        
        deploy_url = f"https://{deployment.environment.project.slug}-{deployment.deployment_id[:8]}.herokuapp.com"
        deployment.mark_as_success(deploy_url)
        return True
    
    def _deploy_generic(self, deployment: Deployment) -> bool:
        """Generic deployment handler."""
        import time
        time.sleep(2)  # Simulate build time
        
        deploy_url = f"https://{deployment.environment.project.slug}.lovable.dev"
        deployment.mark_as_success(deploy_url)
        return True


class MonitoringService:
    """
    Service for monitoring deployed applications.
    """
    
    @staticmethod
    def check_uptime(environment: Environment) -> Dict[str, Any]:
        """Check application uptime."""
        # Simulate uptime check
        import random
        
        is_up = random.random() > 0.05  # 95% uptime simulation
        response_time = random.randint(50, 500)  # ms
        
        return {
            'is_up': is_up,
            'response_time': response_time,
            'status_code': 200 if is_up else 503,
            'checked_at': timezone.now(),
        }
    
    @staticmethod
    def check_performance(environment: Environment) -> Dict[str, Any]:
        """Check application performance metrics."""
        import random
        
        return {
            'cpu_usage': random.uniform(10, 80),  # Percentage
            'memory_usage': random.uniform(20, 70),  # Percentage
            'disk_usage': random.uniform(15, 60),  # Percentage
            'request_rate': random.randint(10, 100),  # Requests per minute
            'error_rate': random.uniform(0, 5),  # Percentage
            'checked_at': timezone.now(),
        }
    
    @classmethod
    def create_alert_if_needed(cls, environment: Environment, metrics: Dict[str, Any]):
        """Create monitoring alerts based on metrics."""
        # Check for high error rate
        if metrics.get('error_rate', 0) > 5:
            MonitoringAlert.objects.get_or_create(
                environment=environment,
                alert_type='error_rate',
                is_resolved=False,
                defaults={
                    'severity': 'error',
                    'title': 'High Error Rate Detected',
                    'message': f"Error rate is {metrics['error_rate']:.1f}% (threshold: 5%)",
                    'metric_value': metrics['error_rate'],
                    'threshold_value': 5.0,
                }
            )
        
        # Check for high CPU usage
        if metrics.get('cpu_usage', 0) > 80:
            MonitoringAlert.objects.get_or_create(
                environment=environment,
                alert_type='resource_usage',
                is_resolved=False,
                defaults={
                    'severity': 'warning',
                    'title': 'High CPU Usage',
                    'message': f"CPU usage is {metrics['cpu_usage']:.1f}% (threshold: 80%)",
                    'metric_value': metrics['cpu_usage'],
                    'threshold_value': 80.0,
                }
            )


class WebhookService:
    """
    Service for managing deployment webhooks.
    """
    
    @staticmethod
    def trigger_webhooks(project: Project, event: str, data: Dict[str, Any]):
        """Trigger webhooks for deployment events."""
        # Get all active hooks and filter events in Python (SQLite doesn't support JSONField contains)
        hooks = project.deployment_hooks.filter(is_active=True)
        hooks = [hook for hook in hooks if event in hook.events]
        
        for hook in hooks:
            try:
                WebhookService._send_webhook(hook, event, data)
                hook.success_count += 1
                hook.last_triggered = timezone.now()
                hook.save(update_fields=['success_count', 'last_triggered'])
            except Exception as e:
                hook.failure_count += 1
                hook.save(update_fields=['failure_count'])
    
    @staticmethod
    def _send_webhook(hook: DeploymentHook, event: str, data: Dict[str, Any]):
        """Send webhook request."""
        import requests
        
        payload = {
            'event': event,
            'timestamp': timezone.now().isoformat(),
            'project': hook.project.name,
            'data': data,
        }
        
        headers = {
            'Content-Type': 'application/json',
            'User-Agent': 'Lovable-Webhook/1.0',
        }
        
        if hook.secret_token:
            headers['X-Lovable-Signature'] = hook.secret_token
        
        headers.update(hook.custom_headers)
        
        response = requests.post(
            hook.url,
            json=payload,
            headers=headers,
            timeout=30
        )
        
        response.raise_for_status()


class DeploymentOrchestrator:
    """
    Main orchestrator for deployment workflows.
    """
    
    @classmethod
    def create_deployment(cls, environment: Environment, **kwargs) -> Deployment:
        """Create and start a new deployment."""
        deployment = Deployment.objects.create(
            environment=environment,
            deployment_id=str(uuid.uuid4())[:8],
            **kwargs
        )
        
        # Trigger webhook
        WebhookService.trigger_webhooks(
            environment.project,
            'deployment_started',
            {'deployment_id': deployment.deployment_id, 'environment': environment.name}
        )
        
        return deployment
    
    @classmethod
    def execute_deployment(cls, deployment: Deployment) -> bool:
        """Execute the full deployment workflow."""
        try:
            # Get deployment configuration
            config = deployment.environment.project.deployment_config
            
            # Initialize cloud deployment service
            cloud_service = CloudDeploymentService(config)
            
            # Execute deployment
            success = cloud_service.deploy(deployment)
            
            if success:
                # Trigger success webhook
                WebhookService.trigger_webhooks(
                    deployment.environment.project,
                    'deployment_success',
                    {
                        'deployment_id': deployment.deployment_id,
                        'environment': deployment.environment.name,
                        'deploy_url': deployment.deploy_url,
                    }
                )
            else:
                # Trigger failure webhook
                WebhookService.trigger_webhooks(
                    deployment.environment.project,
                    'deployment_failed',
                    {
                        'deployment_id': deployment.deployment_id,
                        'environment': deployment.environment.name,
                        'error': deployment.error_message,
                    }
                )
            
            return success
            
        except Exception as e:
            deployment.mark_as_failed(str(e))
            return False 