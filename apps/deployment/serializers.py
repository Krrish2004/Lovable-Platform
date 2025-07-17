"""
Serializers for deployment app.
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    Environment, DeploymentConfig, Deployment, BuildCache,
    MonitoringAlert, DeploymentHook, DeploymentLog
)
from apps.projects.serializers import ProjectDetailSerializer
from apps.users.serializers import UserSerializer

User = get_user_model()


class EnvironmentSerializer(serializers.ModelSerializer):
    """Serializer for deployment environments."""
    
    project = ProjectDetailSerializer(read_only=True)
    full_domain = serializers.ReadOnlyField()
    deployments_count = serializers.SerializerMethodField()
    latest_deployment = serializers.SerializerMethodField()
    
    class Meta:
        model = Environment
        fields = [
            'id', 'project', 'name', 'environment_type', 'domain',
            'subdomain', 'is_active', 'auto_deploy', 'git_branch',
            'auto_deploy_branch', 'environment_variables', 'secrets',
            'cpu_limit', 'memory_limit', 'storage_size', 'full_domain',
            'deployments_count', 'latest_deployment', 'created_at', 'updated_at'
        ]
        read_only_fields = ['project']
    
    def get_deployments_count(self, obj):
        """Get total number of deployments."""
        return obj.deployments.count()
    
    def get_latest_deployment(self, obj):
        """Get latest deployment."""
        latest = obj.deployments.first()
        if latest:
            return DeploymentListSerializer(latest).data
        return None


class DeploymentConfigSerializer(serializers.ModelSerializer):
    """Serializer for deployment configuration."""
    
    project = ProjectDetailSerializer(read_only=True)
    cloud_provider_display = serializers.CharField(source='get_cloud_provider_display', read_only=True)
    deployment_type_display = serializers.CharField(source='get_deployment_type_display', read_only=True)
    
    class Meta:
        model = DeploymentConfig
        fields = [
            'id', 'project', 'cloud_provider', 'cloud_provider_display',
            'deployment_type', 'deployment_type_display', 'region',
            'docker_image', 'docker_registry', 'dockerfile_path',
            'build_command', 'start_command', 'install_command',
            'framework', 'node_version', 'python_version',
            'ssl_enabled', 'force_https', 'custom_domain',
            'enable_caching', 'enable_compression', 'enable_cdn',
            'enable_monitoring', 'enable_logging', 'health_check_path',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['project', 'framework']


class DeploymentListSerializer(serializers.ModelSerializer):
    """Serializer for deployment list view."""
    
    environment_name = serializers.CharField(source='environment.name', read_only=True)
    deployed_by = UserSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    trigger_type_display = serializers.CharField(source='get_trigger_type_display', read_only=True)
    duration = serializers.ReadOnlyField()
    
    class Meta:
        model = Deployment
        fields = [
            'id', 'deployment_id', 'environment_name', 'deployed_by',
            'status', 'status_display', 'trigger_type', 'trigger_type_display',
            'git_commit_hash', 'git_branch', 'git_message', 'git_author',
            'deploy_url', 'preview_url', 'duration', 'started_at',
            'completed_at', 'created_at'
        ]


class DeploymentDetailSerializer(serializers.ModelSerializer):
    """Serializer for deployment detail view."""
    
    environment = EnvironmentSerializer(read_only=True)
    deployed_by = UserSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    trigger_type_display = serializers.CharField(source='get_trigger_type_display', read_only=True)
    duration = serializers.ReadOnlyField()
    logs_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Deployment
        fields = [
            'id', 'deployment_id', 'environment', 'deployed_by',
            'status', 'status_display', 'trigger_type', 'trigger_type_display',
            'git_commit_hash', 'git_branch', 'git_message', 'git_author',
            'build_logs', 'build_duration', 'build_size',
            'deploy_url', 'preview_url', 'started_at', 'completed_at',
            'duration', 'metadata', 'error_message', 'logs_count',
            'created_at', 'updated_at'
        ]
    
    def get_logs_count(self, obj):
        """Get number of deployment logs."""
        return obj.logs.count()


class BuildCacheSerializer(serializers.ModelSerializer):
    """Serializer for build cache."""
    
    project = ProjectDetailSerializer(read_only=True)
    is_expired = serializers.ReadOnlyField()
    
    class Meta:
        model = BuildCache
        fields = [
            'id', 'project', 'cache_key', 'cache_type', 'cache_data',
            'size_bytes', 'hit_count', 'last_hit', 'expires_at',
            'is_expired', 'created_at', 'updated_at'
        ]
        read_only_fields = ['project', 'hit_count', 'last_hit']


class MonitoringAlertSerializer(serializers.ModelSerializer):
    """Serializer for monitoring alerts."""
    
    environment = EnvironmentSerializer(read_only=True)
    resolved_by = UserSerializer(read_only=True)
    alert_type_display = serializers.CharField(source='get_alert_type_display', read_only=True)
    severity_display = serializers.CharField(source='get_severity_display', read_only=True)
    
    class Meta:
        model = MonitoringAlert
        fields = [
            'id', 'environment', 'alert_type', 'alert_type_display',
            'severity', 'severity_display', 'title', 'message',
            'metric_value', 'threshold_value', 'is_resolved',
            'resolved_at', 'resolved_by', 'notification_sent',
            'notification_channels', 'created_at'
        ]
        read_only_fields = ['resolved_by', 'resolved_at']


class DeploymentHookSerializer(serializers.ModelSerializer):
    """Serializer for deployment hooks."""
    
    project = ProjectDetailSerializer(read_only=True)
    
    class Meta:
        model = DeploymentHook
        fields = [
            'id', 'project', 'name', 'url', 'events', 'is_active',
            'secret_token', 'custom_headers', 'last_triggered',
            'success_count', 'failure_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['project', 'last_triggered', 'success_count', 'failure_count']


class DeploymentLogSerializer(serializers.ModelSerializer):
    """Serializer for deployment logs."""
    
    deployment_id = serializers.CharField(source='deployment.deployment_id', read_only=True)
    level_display = serializers.CharField(source='get_level_display', read_only=True)
    
    class Meta:
        model = DeploymentLog
        fields = [
            'id', 'deployment_id', 'level', 'level_display', 'message',
            'step', 'metadata', 'duration_ms', 'created_at'
        ]


class EnvironmentCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating environments."""
    
    project_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = Environment
        fields = [
            'project_id', 'name', 'environment_type', 'domain',
            'subdomain', 'auto_deploy', 'git_branch', 'auto_deploy_branch',
            'environment_variables', 'cpu_limit', 'memory_limit', 'storage_size'
        ]
    
    def create(self, validated_data):
        """Create environment with project."""
        from apps.projects.models import Project
        
        project_id = validated_data.pop('project_id')
        project = Project.objects.get(id=project_id)
        validated_data['project'] = project
        
        return super().create(validated_data)


class DeploymentCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating deployments."""
    
    environment_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = Deployment
        fields = [
            'environment_id', 'trigger_type', 'git_commit_hash',
            'git_branch', 'git_message', 'git_author'
        ]
    
    def create(self, validated_data):
        """Create deployment with environment."""
        environment_id = validated_data.pop('environment_id')
        environment = Environment.objects.get(id=environment_id)
        
        # Auto-generate deployment ID
        import uuid
        validated_data['deployment_id'] = str(uuid.uuid4())[:8]
        validated_data['environment'] = environment
        validated_data['deployed_by'] = self.context['request'].user
        
        return super().create(validated_data)


class DeploymentConfigCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating deployment configurations."""
    
    project_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = DeploymentConfig
        fields = [
            'project_id', 'cloud_provider', 'deployment_type', 'region',
            'docker_registry', 'build_command', 'start_command',
            'install_command', 'node_version', 'python_version',
            'ssl_enabled', 'force_https', 'custom_domain',
            'enable_caching', 'enable_compression', 'enable_cdn',
            'enable_monitoring', 'enable_logging', 'health_check_path'
        ]
    
    def create(self, validated_data):
        """Create deployment config with auto-detected framework."""
        from apps.projects.models import Project
        from .services import DeploymentFrameworkDetector
        
        project_id = validated_data.pop('project_id')
        project = Project.objects.get(id=project_id)
        
        # Auto-detect framework
        framework = DeploymentFrameworkDetector.detect_framework(project)
        build_config = DeploymentFrameworkDetector.get_build_config(framework)
        
        # Set defaults from framework detection
        validated_data['project'] = project
        validated_data['framework'] = framework
        validated_data.setdefault('build_command', build_config['build_command'])
        validated_data.setdefault('start_command', build_config['start_command'])
        validated_data.setdefault('install_command', build_config['install_command'])
        
        return super().create(validated_data)


class MonitoringMetricsSerializer(serializers.Serializer):
    """Serializer for monitoring metrics."""
    
    is_up = serializers.BooleanField()
    response_time = serializers.IntegerField()
    status_code = serializers.IntegerField()
    cpu_usage = serializers.FloatField()
    memory_usage = serializers.FloatField()
    disk_usage = serializers.FloatField()
    request_rate = serializers.IntegerField()
    error_rate = serializers.FloatField()
    checked_at = serializers.DateTimeField()


class WebhookTestSerializer(serializers.Serializer):
    """Serializer for testing webhooks."""
    
    url = serializers.URLField()
    events = serializers.ListField(child=serializers.CharField())
    secret_token = serializers.CharField(required=False, allow_blank=True)
    custom_headers = serializers.DictField(required=False) 