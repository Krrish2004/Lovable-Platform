"""
Management command to create test data for deployment app.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from apps.projects.models import Project
from apps.deployment.models import (
    Environment, DeploymentConfig, Deployment, BuildCache,
    MonitoringAlert, DeploymentHook, DeploymentLog
)
from apps.deployment.services import DeploymentFrameworkDetector

User = get_user_model()


class Command(BaseCommand):
    help = 'Create test data for deployment app'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--clean',
            action='store_true',
            help='Clean existing deployment data first',
        )
    
    def handle(self, *args, **options):
        if options['clean']:
            self.stdout.write('Cleaning existing deployment data...')
            Environment.objects.all().delete()
            DeploymentConfig.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('Cleaned deployment data'))
        
        self.stdout.write('Creating deployment test data...')
        
        # Get or create test users
        admin_user, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@lovable.dev',
                'first_name': 'Admin',
                'last_name': 'User',
                'is_superuser': True,
                'is_staff': True,
            }
        )
        
        test_user, _ = User.objects.get_or_create(
            username='testuser',
            defaults={
                'email': 'test@lovable.dev',
                'first_name': 'Test',
                'last_name': 'User',
            }
        )
        
        # Get test project
        try:
            project = Project.objects.get(name='My First Lovable Project')
        except Project.DoesNotExist:
            self.stdout.write(self.style.ERROR('Test project not found. Run create_projects_test_data first.'))
            return
        
        # Auto-detect framework
        framework = DeploymentFrameworkDetector.detect_framework(project)
        build_config = DeploymentFrameworkDetector.get_build_config(framework)
        
        # Create deployment configuration
        deployment_config, created = DeploymentConfig.objects.get_or_create(
            project=project,
            defaults={
                'cloud_provider': 'vercel',
                'deployment_type': 'serverless',
                'region': 'us-east-1',
                'framework': framework,
                'build_command': build_config['build_command'],
                'start_command': build_config['start_command'],
                'install_command': build_config['install_command'],
                'node_version': '18',
                'python_version': '3.11',
                'ssl_enabled': True,
                'force_https': True,
                'enable_caching': True,
                'enable_compression': True,
                'enable_cdn': True,
                'enable_monitoring': True,
                'enable_logging': True,
                'health_check_path': '/health/',
            }
        )
        
        # Create environments
        environments_data = [
            {
                'name': 'development',
                'environment_type': 'development',
                'subdomain': 'dev-myproject',
                'auto_deploy': True,
                'git_branch': 'develop',
                'auto_deploy_branch': 'develop',
                'cpu_limit': '500m',
                'memory_limit': '256Mi',
                'storage_size': '5Gi',
                'environment_variables': {
                    'NODE_ENV': 'development',
                    'DEBUG': 'true',
                    'API_URL': 'https://api-dev.lovable.dev',
                },
            },
            {
                'name': 'staging',
                'environment_type': 'staging',
                'subdomain': 'staging-myproject',
                'auto_deploy': True,
                'git_branch': 'main',
                'auto_deploy_branch': 'main',
                'cpu_limit': '1000m',
                'memory_limit': '512Mi',
                'storage_size': '10Gi',
                'environment_variables': {
                    'NODE_ENV': 'production',
                    'DEBUG': 'false',
                    'API_URL': 'https://api-staging.lovable.dev',
                },
            },
            {
                'name': 'production',
                'environment_type': 'production',
                'domain': 'myproject.lovable.dev',
                'auto_deploy': False,
                'git_branch': 'main',
                'cpu_limit': '2000m',
                'memory_limit': '1Gi',
                'storage_size': '20Gi',
                'environment_variables': {
                    'NODE_ENV': 'production',
                    'DEBUG': 'false',
                    'API_URL': 'https://api.lovable.dev',
                },
            },
        ]
        
        environments = []
        for env_data in environments_data:
            environment, created = Environment.objects.get_or_create(
                project=project,
                name=env_data['name'],
                defaults=env_data
            )
            environments.append(environment)
        
        # Create deployments
        deployments_data = [
            {
                'environment': environments[0],  # development
                'status': 'success',
                'trigger_type': 'git_push',
                'git_commit_hash': 'abc123def456',
                'git_branch': 'develop',
                'git_message': 'feat: add new dashboard component',
                'git_author': 'test@lovable.dev',
                'deploy_url': 'https://dev-myproject.vercel.app',
                'deployed_by': test_user,
            },
            {
                'environment': environments[1],  # staging
                'status': 'success',
                'trigger_type': 'manual',
                'git_commit_hash': 'def456ghi789',
                'git_branch': 'main',
                'git_message': 'release: v1.2.0',
                'git_author': 'admin@lovable.dev',
                'deploy_url': 'https://staging-myproject.vercel.app',
                'deployed_by': admin_user,
            },
            {
                'environment': environments[2],  # production
                'status': 'building',
                'trigger_type': 'manual',
                'git_commit_hash': 'ghi789jkl012',
                'git_branch': 'main',
                'git_message': 'hotfix: critical security patch',
                'git_author': 'admin@lovable.dev',
                'deployed_by': admin_user,
            },
            {
                'environment': environments[0],  # development
                'status': 'failed',
                'trigger_type': 'git_push',
                'git_commit_hash': 'jkl012mno345',
                'git_branch': 'develop',
                'git_message': 'fix: broken test cases',
                'git_author': 'test@lovable.dev',
                'error_message': 'Build failed: npm test returned exit code 1',
                'deployed_by': test_user,
            },
        ]
        
        deployments = []
        for i, deploy_data in enumerate(deployments_data):
            deployment = Deployment.objects.create(
                deployment_id=f'deploy-{i+1:03d}',
                started_at=timezone.now() - timedelta(hours=i+1),
                completed_at=timezone.now() - timedelta(hours=i) if deploy_data['status'] != 'building' else None,
                **deploy_data
            )
            deployments.append(deployment)
        
        # Create deployment logs
        for deployment in deployments[:2]:  # Only for completed deployments
            logs_data = [
                ('info', 'Starting deployment process...', 'init'),
                ('info', 'Installing dependencies...', 'install'),
                ('info', 'Running build command...', 'build'),
                ('info', 'Build completed successfully', 'build'),
                ('info', 'Deploying to cloud provider...', 'deploy'),
                ('info', 'Deployment completed successfully', 'deploy'),
            ]
            
            for level, message, step in logs_data:
                DeploymentLog.objects.create(
                    deployment=deployment,
                    level=level,
                    message=message,
                    step=step,
                    duration_ms=1000 + (len(message) * 10),  # Simulate duration
                )
        
        # Create build cache entries
        cache_entries = [
            {
                'cache_key': f'{project.slug}-dependencies-node-modules',
                'cache_type': 'dependencies',
                'cache_data': {'packages': ['react', 'typescript', 'vite'], 'size': '45MB'},
                'size_bytes': 47185920,  # ~45MB
                'hit_count': 12,
                'last_hit': timezone.now() - timedelta(hours=2),
            },
            {
                'cache_key': f'{project.slug}-build-assets',
                'cache_type': 'assets',
                'cache_data': {'files': ['bundle.js', 'styles.css'], 'size': '2.1MB'},
                'size_bytes': 2203648,  # ~2.1MB
                'hit_count': 8,
                'last_hit': timezone.now() - timedelta(hours=1),
            },
        ]
        
        for cache_data in cache_entries:
            BuildCache.objects.create(
                project=project,
                expires_at=timezone.now() + timedelta(days=7),
                **cache_data
            )
        
        # Create monitoring alerts
        alerts_data = [
            {
                'environment': environments[2],  # production
                'alert_type': 'uptime',
                'severity': 'error',
                'title': 'Service Downtime Detected',
                'message': 'Production service has been down for 5 minutes',
                'metric_value': 0.0,
                'threshold_value': 99.0,
                'is_resolved': True,
                'resolved_by': admin_user,
                'resolved_at': timezone.now() - timedelta(hours=1),
            },
            {
                'environment': environments[1],  # staging
                'alert_type': 'performance',
                'severity': 'warning',
                'title': 'High Response Time',
                'message': 'Average response time is above 2 seconds',
                'metric_value': 2.5,
                'threshold_value': 2.0,
                'is_resolved': False,
            },
        ]
        
        for alert_data in alerts_data:
            MonitoringAlert.objects.create(**alert_data)
        
        # Create deployment hooks
        hooks_data = [
            {
                'name': 'Slack Notifications',
                'url': 'https://hooks.slack.com/services/T1234/B5678/abcdef123456',
                'events': ['deployment_success', 'deployment_failed', 'alert_triggered'],
                'is_active': True,
                'secret_token': 'slack-webhook-secret-123',
                'success_count': 15,
                'failure_count': 2,
                'last_triggered': timezone.now() - timedelta(hours=3),
            },
            {
                'name': 'Discord Notifications',
                'url': 'https://discord.com/api/webhooks/1234567890/abcdef123456',
                'events': ['deployment_success', 'deployment_failed'],
                'is_active': True,
                'success_count': 10,
                'failure_count': 0,
                'last_triggered': timezone.now() - timedelta(hours=1),
            },
        ]
        
        for hook_data in hooks_data:
            DeploymentHook.objects.create(
                project=project,
                **hook_data
            )
        
        self.stdout.write(self.style.SUCCESS(f'Created deployment test data:'))
        self.stdout.write(f'  - Deployment config: {deployment_config.get_cloud_provider_display()}')
        self.stdout.write(f'  - Environments: {Environment.objects.filter(project=project).count()}')
        self.stdout.write(f'  - Deployments: {Deployment.objects.filter(environment__project=project).count()}')
        self.stdout.write(f'  - Build cache entries: {BuildCache.objects.filter(project=project).count()}')
        self.stdout.write(f'  - Monitoring alerts: {MonitoringAlert.objects.filter(environment__project=project).count()}')
        self.stdout.write(f'  - Deployment hooks: {DeploymentHook.objects.filter(project=project).count()}')
        self.stdout.write(f'  - Deployment logs: {DeploymentLog.objects.filter(deployment__environment__project=project).count()}')
        
        self.stdout.write(self.style.SUCCESS('Deployment test data created successfully!')) 