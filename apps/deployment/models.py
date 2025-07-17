"""
Deployment models for infrastructure and deployment management.
"""

from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import URLValidator, RegexValidator
from apps.common.models import TimestampedModel
from apps.projects.models import Project


class Environment(TimestampedModel):
    """
    Deployment environment (dev, staging, production).
    """
    ENVIRONMENT_TYPES = (
        ('development', 'Development'),
        ('testing', 'Testing'),
        ('staging', 'Staging'),
        ('production', 'Production'),
    )
    
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='environments'
    )
    name = models.CharField(max_length=100)
    environment_type = models.CharField(max_length=20, choices=ENVIRONMENT_TYPES)
    
    # Environment configuration
    domain = models.CharField(max_length=255, blank=True)
    subdomain = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    auto_deploy = models.BooleanField(default=False)
    
    # Branch configuration
    git_branch = models.CharField(max_length=100, default='main')
    auto_deploy_branch = models.CharField(max_length=100, blank=True)
    
    # Environment variables
    environment_variables = models.JSONField(default=dict, blank=True)
    secrets = models.JSONField(default=dict, blank=True)  # Encrypted in production
    
    # Resource configuration
    cpu_limit = models.CharField(max_length=20, default='1000m')
    memory_limit = models.CharField(max_length=20, default='512Mi')
    storage_size = models.CharField(max_length=20, default='10Gi')
    
    class Meta:
        unique_together = ['project', 'name']
        indexes = [
            models.Index(fields=['project', 'environment_type']),
            models.Index(fields=['is_active']),
        ]
        ordering = ['environment_type', 'name']
    
    def __str__(self):
        return f"{self.project.name} - {self.name}"
    
    @property
    def full_domain(self):
        """Get the full domain URL."""
        if self.domain:
            return self.domain
        if self.subdomain:
            return f"{self.subdomain}.lovable.dev"
        return None


class DeploymentConfig(TimestampedModel):
    """
    Deployment configuration and settings.
    """
    CLOUD_PROVIDERS = (
        ('aws', 'Amazon Web Services'),
        ('gcp', 'Google Cloud Platform'),
        ('azure', 'Microsoft Azure'),
        ('digitalocean', 'DigitalOcean'),
        ('vercel', 'Vercel'),
        ('netlify', 'Netlify'),
        ('heroku', 'Heroku'),
        ('railway', 'Railway'),
        ('render', 'Render'),
    )
    
    DEPLOYMENT_TYPES = (
        ('container', 'Container (Docker)'),
        ('serverless', 'Serverless'),
        ('static', 'Static Site'),
        ('traditional', 'Traditional VPS'),
    )
    
    project = models.OneToOneField(
        Project,
        on_delete=models.CASCADE,
        related_name='deployment_config'
    )
    
    # Provider configuration
    cloud_provider = models.CharField(max_length=20, choices=CLOUD_PROVIDERS)
    deployment_type = models.CharField(max_length=20, choices=DEPLOYMENT_TYPES)
    region = models.CharField(max_length=50, default='us-east-1')
    
    # Container configuration
    docker_image = models.CharField(max_length=255, blank=True)
    docker_registry = models.CharField(max_length=255, blank=True)
    dockerfile_path = models.CharField(max_length=255, default='Dockerfile')
    
    # Build configuration
    build_command = models.TextField(default='npm run build')
    start_command = models.TextField(default='npm start')
    install_command = models.TextField(default='npm install')
    
    # Framework detection
    framework = models.CharField(max_length=50, blank=True)  # Auto-detected
    node_version = models.CharField(max_length=20, default='18')
    python_version = models.CharField(max_length=20, default='3.11')
    
    # SSL and security
    ssl_enabled = models.BooleanField(default=True)
    force_https = models.BooleanField(default=True)
    custom_domain = models.CharField(max_length=255, blank=True)
    
    # Performance settings
    enable_caching = models.BooleanField(default=True)
    enable_compression = models.BooleanField(default=True)
    enable_cdn = models.BooleanField(default=True)
    
    # Monitoring
    enable_monitoring = models.BooleanField(default=True)
    enable_logging = models.BooleanField(default=True)
    health_check_path = models.CharField(max_length=255, default='/health')
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.project.name} - {self.get_cloud_provider_display()}"


class Deployment(TimestampedModel):
    """
    Individual deployment record.
    """
    DEPLOYMENT_STATUS = (
        ('pending', 'Pending'),
        ('building', 'Building'),
        ('deploying', 'Deploying'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
        ('rollback', 'Rollback'),
    )
    
    TRIGGER_TYPES = (
        ('manual', 'Manual'),
        ('git_push', 'Git Push'),
        ('api', 'API'),
        ('schedule', 'Scheduled'),
        ('rollback', 'Rollback'),
    )
    
    environment = models.ForeignKey(
        Environment,
        on_delete=models.CASCADE,
        related_name='deployments'
    )
    deployed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deployments'
    )
    
    # Deployment details
    deployment_id = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=20, choices=DEPLOYMENT_STATUS, default='pending')
    trigger_type = models.CharField(max_length=20, choices=TRIGGER_TYPES, default='manual')
    
    # Git information
    git_commit_hash = models.CharField(max_length=40, blank=True)
    git_branch = models.CharField(max_length=100, blank=True)
    git_message = models.TextField(blank=True)
    git_author = models.CharField(max_length=255, blank=True)
    
    # Build information
    build_logs = models.TextField(blank=True)
    build_duration = models.DurationField(null=True, blank=True)
    build_size = models.BigIntegerField(null=True, blank=True)  # In bytes
    
    # Deployment information
    deploy_url = models.URLField(blank=True)
    preview_url = models.URLField(blank=True)
    
    # Timing
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    metadata = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['environment', 'status']),
            models.Index(fields=['deployment_id']),
            models.Index(fields=['git_commit_hash']),
            models.Index(fields=['-created_at']),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.environment.name} - {self.deployment_id}"
    
    @property
    def duration(self):
        """Get deployment duration."""
        if self.started_at and self.completed_at:
            return self.completed_at - self.started_at
        return None
    
    def mark_as_building(self):
        """Mark deployment as building."""
        self.status = 'building'
        self.started_at = timezone.now()
        self.save(update_fields=['status', 'started_at'])
    
    def mark_as_success(self, deploy_url=None):
        """Mark deployment as successful."""
        self.status = 'success'
        self.completed_at = timezone.now()
        if deploy_url:
            self.deploy_url = deploy_url
        self.save(update_fields=['status', 'completed_at', 'deploy_url'])
    
    def mark_as_failed(self, error_message=None):
        """Mark deployment as failed."""
        self.status = 'failed'
        self.completed_at = timezone.now()
        if error_message:
            self.error_message = error_message
        self.save(update_fields=['status', 'completed_at', 'error_message'])


class BuildCache(TimestampedModel):
    """
    Build cache for faster deployments.
    """
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='build_caches'
    )
    
    cache_key = models.CharField(max_length=255, unique=True)
    cache_type = models.CharField(max_length=50)  # dependencies, assets, etc.
    cache_data = models.JSONField(default=dict)
    
    # Cache metadata
    size_bytes = models.BigIntegerField(default=0)
    hit_count = models.PositiveIntegerField(default=0)
    last_hit = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['project', 'cache_type']),
            models.Index(fields=['cache_key']),
            models.Index(fields=['expires_at']),
        ]
        ordering = ['-last_hit']
    
    def __str__(self):
        return f"{self.project.name} - {self.cache_type}"
    
    @property
    def is_expired(self):
        """Check if cache is expired."""
        if self.expires_at:
            return timezone.now() > self.expires_at
        return False
    
    def hit(self):
        """Record cache hit."""
        self.hit_count += 1
        self.last_hit = timezone.now()
        self.save(update_fields=['hit_count', 'last_hit'])


class MonitoringAlert(TimestampedModel):
    """
    Monitoring alerts and notifications.
    """
    ALERT_TYPES = (
        ('uptime', 'Uptime'),
        ('performance', 'Performance'),
        ('error_rate', 'Error Rate'),
        ('resource_usage', 'Resource Usage'),
        ('security', 'Security'),
        ('ssl_expiry', 'SSL Expiry'),
    )
    
    SEVERITY_LEVELS = (
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('error', 'Error'),
        ('critical', 'Critical'),
    )
    
    environment = models.ForeignKey(
        Environment,
        on_delete=models.CASCADE,
        related_name='monitoring_alerts'
    )
    
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPES)
    severity = models.CharField(max_length=20, choices=SEVERITY_LEVELS)
    title = models.CharField(max_length=255)
    message = models.TextField()
    
    # Alert data
    metric_value = models.FloatField(null=True, blank=True)
    threshold_value = models.FloatField(null=True, blank=True)
    
    # Status
    is_resolved = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_alerts'
    )
    
    # Notification
    notification_sent = models.BooleanField(default=False)
    notification_channels = models.JSONField(default=list, blank=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['environment', 'alert_type']),
            models.Index(fields=['severity', 'is_resolved']),
            models.Index(fields=['-created_at']),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.environment.name} - {self.title}"
    
    def resolve(self, resolved_by_user=None):
        """Mark alert as resolved."""
        self.is_resolved = True
        self.resolved_at = timezone.now()
        self.resolved_by = resolved_by_user
        self.save(update_fields=['is_resolved', 'resolved_at', 'resolved_by'])


class DeploymentHook(TimestampedModel):
    """
    Webhook configuration for deployment events.
    """
    HOOK_EVENTS = (
        ('deployment_started', 'Deployment Started'),
        ('deployment_success', 'Deployment Success'),
        ('deployment_failed', 'Deployment Failed'),
        ('environment_created', 'Environment Created'),
        ('alert_triggered', 'Alert Triggered'),
    )
    
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='deployment_hooks'
    )
    
    name = models.CharField(max_length=100)
    url = models.URLField()
    events = models.JSONField(default=list)  # List of HOOK_EVENTS
    is_active = models.BooleanField(default=True)
    
    # Authentication
    secret_token = models.CharField(max_length=255, blank=True)
    custom_headers = models.JSONField(default=dict, blank=True)
    
    # Statistics
    last_triggered = models.DateTimeField(null=True, blank=True)
    success_count = models.PositiveIntegerField(default=0)
    failure_count = models.PositiveIntegerField(default=0)
    
    class Meta:
        unique_together = ['project', 'name']
        indexes = [
            models.Index(fields=['project', 'is_active']),
        ]
        ordering = ['name']
    
    def __str__(self):
        return f"{self.project.name} - {self.name}"


class DeploymentLog(TimestampedModel):
    """
    Deployment activity logs.
    """
    LOG_LEVELS = (
        ('debug', 'Debug'),
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('error', 'Error'),
    )
    
    deployment = models.ForeignKey(
        Deployment,
        on_delete=models.CASCADE,
        related_name='logs'
    )
    
    level = models.CharField(max_length=20, choices=LOG_LEVELS, default='info')
    message = models.TextField()
    step = models.CharField(max_length=100, blank=True)  # build, test, deploy, etc.
    
    # Metadata
    metadata = models.JSONField(default=dict, blank=True)
    duration_ms = models.PositiveIntegerField(null=True, blank=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['deployment', 'level']),
            models.Index(fields=['deployment', 'step']),
            models.Index(fields=['-created_at']),
        ]
        ordering = ['created_at']
    
    def __str__(self):
        return f"{self.deployment.deployment_id} - {self.level}: {self.message[:50]}" 