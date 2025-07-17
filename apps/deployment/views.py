"""
Views for deployment app.
"""

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Q, Count, Avg
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from .models import (
    Environment, DeploymentConfig, Deployment, BuildCache,
    MonitoringAlert, DeploymentHook, DeploymentLog
)
from .serializers import (
    EnvironmentSerializer, DeploymentConfigSerializer,
    DeploymentListSerializer, DeploymentDetailSerializer,
    BuildCacheSerializer, MonitoringAlertSerializer,
    DeploymentHookSerializer, DeploymentLogSerializer,
    EnvironmentCreateSerializer, DeploymentCreateSerializer,
    DeploymentConfigCreateSerializer, MonitoringMetricsSerializer,
    WebhookTestSerializer
)
from .services import (
    DeploymentOrchestrator, MonitoringService, WebhookService,
    DeploymentFrameworkDetector, ContainerService
)
from apps.projects.models import Project
from apps.projects.permissions import IsProjectOwnerOrCollaborator


class EnvironmentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing deployment environments.
    """
    serializer_class = EnvironmentSerializer
    permission_classes = [permissions.IsAuthenticated, IsProjectOwnerOrCollaborator]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['environment_type', 'is_active', 'auto_deploy']
    search_fields = ['name', 'domain', 'subdomain']
    ordering_fields = ['created_at', 'environment_type', 'name']
    ordering = ['environment_type', 'name']
    
    def get_queryset(self):
        """Filter environments based on user access."""
        user = self.request.user
        
        return Environment.objects.select_related('project').filter(
            Q(project__owner=user) |
            Q(project__collaborators__user=user)
        ).distinct()
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'create':
            return EnvironmentCreateSerializer
        return super().get_serializer_class()
    
    @action(detail=True, methods=['get'])
    def deployments(self, request, pk=None):
        """Get deployments for environment."""
        environment = self.get_object()
        deployments = environment.deployments.select_related('deployed_by').order_by('-created_at')
        
        # Pagination
        page = self.paginate_queryset(deployments)
        if page is not None:
            serializer = DeploymentListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = DeploymentListSerializer(deployments, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def deploy(self, request, pk=None):
        """Trigger deployment for environment."""
        environment = self.get_object()
        
        # Create deployment
        deployment_data = {
            'trigger_type': 'manual',
            'git_branch': environment.git_branch,
            **request.data
        }
        
        deployment = DeploymentOrchestrator.create_deployment(
            environment=environment,
            deployed_by=request.user,
            **deployment_data
        )
        
        # Execute deployment asynchronously (in production, use Celery)
        success = DeploymentOrchestrator.execute_deployment(deployment)
        
        serializer = DeploymentDetailSerializer(deployment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['get'])
    def metrics(self, request, pk=None):
        """Get monitoring metrics for environment."""
        environment = self.get_object()
        
        # Get uptime and performance metrics
        uptime_metrics = MonitoringService.check_uptime(environment)
        performance_metrics = MonitoringService.check_performance(environment)
        
        metrics = {**uptime_metrics, **performance_metrics}
        
        # Create alerts if needed
        MonitoringService.create_alert_if_needed(environment, metrics)
        
        serializer = MonitoringMetricsSerializer(metrics)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def alerts(self, request, pk=None):
        """Get monitoring alerts for environment."""
        environment = self.get_object()
        alerts = environment.monitoring_alerts.order_by('-created_at')
        
        serializer = MonitoringAlertSerializer(alerts, many=True)
        return Response(serializer.data)


class DeploymentConfigViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing deployment configurations.
    """
    serializer_class = DeploymentConfigSerializer
    permission_classes = [permissions.IsAuthenticated, IsProjectOwnerOrCollaborator]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['cloud_provider', 'deployment_type', 'ssl_enabled']
    ordering_fields = ['created_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Filter configs based on user access."""
        user = self.request.user
        
        return DeploymentConfig.objects.select_related('project').filter(
            Q(project__owner=user) |
            Q(project__collaborators__user=user)
        ).distinct()
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'create':
            return DeploymentConfigCreateSerializer
        return super().get_serializer_class()
    
    @action(detail=True, methods=['post'])
    def detect_framework(self, request, pk=None):
        """Auto-detect project framework and update configuration."""
        config = self.get_object()
        
        # Detect framework
        framework = DeploymentFrameworkDetector.detect_framework(config.project)
        build_config = DeploymentFrameworkDetector.get_build_config(framework)
        
        # Update configuration
        config.framework = framework
        config.build_command = build_config['build_command']
        config.start_command = build_config['start_command']
        config.install_command = build_config['install_command']
        config.save()
        
        serializer = self.get_serializer(config)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def dockerfile(self, request, pk=None):
        """Generate Dockerfile for project."""
        config = self.get_object()
        
        container_service = ContainerService()
        dockerfile_content = container_service.generate_dockerfile(
            config.project, 
            config.framework or 'static'
        )
        
        return Response({
            'dockerfile': dockerfile_content,
            'framework': config.framework,
        })


class DeploymentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing deployments.
    """
    serializer_class = DeploymentListSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'trigger_type', 'environment__environment_type']
    search_fields = ['deployment_id', 'git_commit_hash', 'git_message']
    ordering_fields = ['created_at', 'started_at', 'completed_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Filter deployments based on user access."""
        user = self.request.user
        
        return Deployment.objects.select_related(
            'environment__project', 'deployed_by'
        ).filter(
            Q(environment__project__owner=user) |
            Q(environment__project__collaborators__user=user) |
            Q(deployed_by=user)
        ).distinct()
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'retrieve':
            return DeploymentDetailSerializer
        elif self.action == 'create':
            return DeploymentCreateSerializer
        return super().get_serializer_class()
    
    @action(detail=True, methods=['post'])
    def rollback(self, request, pk=None):
        """Rollback to this deployment."""
        deployment = self.get_object()
        
        if deployment.status != 'success':
            return Response(
                {'error': 'Can only rollback to successful deployments'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create rollback deployment
        rollback_deployment = DeploymentOrchestrator.create_deployment(
            environment=deployment.environment,
            deployed_by=request.user,
            trigger_type='rollback',
            git_commit_hash=deployment.git_commit_hash,
            git_branch=deployment.git_branch,
            git_message=f"Rollback to {deployment.deployment_id}",
        )
        
        # Execute rollback
        success = DeploymentOrchestrator.execute_deployment(rollback_deployment)
        
        serializer = DeploymentDetailSerializer(rollback_deployment)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel running deployment."""
        deployment = self.get_object()
        
        if deployment.status not in ['pending', 'building', 'deploying']:
            return Response(
                {'error': 'Can only cancel pending or running deployments'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        deployment.status = 'cancelled'
        deployment.completed_at = timezone.now()
        deployment.save(update_fields=['status', 'completed_at'])
        
        serializer = self.get_serializer(deployment)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def logs(self, request, pk=None):
        """Get deployment logs."""
        deployment = self.get_object()
        logs = deployment.logs.order_by('created_at')
        
        serializer = DeploymentLogSerializer(logs, many=True)
        return Response(serializer.data)


class BuildCacheViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing build cache.
    """
    serializer_class = BuildCacheSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['cache_type', 'project']
    ordering_fields = ['created_at', 'last_hit', 'hit_count']
    ordering = ['-last_hit']
    
    def get_queryset(self):
        """Filter cache based on user access."""
        user = self.request.user
        
        return BuildCache.objects.select_related('project').filter(
            Q(project__owner=user) |
            Q(project__collaborators__user=user)
        ).distinct()
    
    @action(detail=False, methods=['post'])
    def clear_expired(self, request):
        """Clear expired cache entries."""
        expired_count = BuildCache.objects.filter(
            expires_at__lt=timezone.now()
        ).delete()[0]
        
        return Response({
            'message': f'Cleared {expired_count} expired cache entries'
        })


class MonitoringAlertViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for monitoring alerts (read-only).
    """
    serializer_class = MonitoringAlertSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['alert_type', 'severity', 'is_resolved']
    ordering_fields = ['created_at', 'severity']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Filter alerts based on user access."""
        user = self.request.user
        
        return MonitoringAlert.objects.select_related(
            'environment__project', 'resolved_by'
        ).filter(
            Q(environment__project__owner=user) |
            Q(environment__project__collaborators__user=user)
        ).distinct()
    
    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        """Resolve an alert."""
        alert = self.get_object()
        
        if alert.is_resolved:
            return Response(
                {'error': 'Alert is already resolved'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        alert.resolve(request.user)
        serializer = self.get_serializer(alert)
        return Response(serializer.data)


class DeploymentHookViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing deployment hooks.
    """
    serializer_class = DeploymentHookSerializer
    permission_classes = [permissions.IsAuthenticated, IsProjectOwnerOrCollaborator]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['is_active', 'project']
    search_fields = ['name', 'url']
    ordering_fields = ['created_at', 'name', 'last_triggered']
    ordering = ['name']
    
    def get_queryset(self):
        """Filter hooks based on user access."""
        user = self.request.user
        
        return DeploymentHook.objects.select_related('project').filter(
            Q(project__owner=user) |
            Q(project__collaborators__user=user)
        ).distinct()
    
    @action(detail=True, methods=['post'])
    def test(self, request, pk=None):
        """Test webhook endpoint."""
        hook = self.get_object()
        
        try:
            WebhookService._send_webhook(
                hook,
                'test',
                {'message': 'Test webhook from Lovable'}
            )
            
            return Response({'message': 'Webhook test successful'})
        except Exception as e:
            return Response(
                {'error': f'Webhook test failed: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )


class DeploymentLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for deployment logs (read-only).
    """
    serializer_class = DeploymentLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['level', 'step', 'deployment']
    ordering_fields = ['created_at']
    ordering = ['created_at']
    
    def get_queryset(self):
        """Filter logs based on user access."""
        user = self.request.user
        
        return DeploymentLog.objects.select_related(
            'deployment__environment__project'
        ).filter(
            Q(deployment__environment__project__owner=user) |
            Q(deployment__environment__project__collaborators__user=user) |
            Q(deployment__deployed_by=user)
        ).distinct()


class DeploymentStatsView(viewsets.GenericViewSet):
    """
    ViewSet for deployment statistics and analytics.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        """Get deployment dashboard statistics."""
        user = request.user
        
        # Get user's projects
        projects = Project.objects.filter(
            Q(owner=user) | Q(collaborators__user=user)
        ).distinct()
        
        # Get statistics
        total_deployments = Deployment.objects.filter(
            environment__project__in=projects
        ).count()
        
        successful_deployments = Deployment.objects.filter(
            environment__project__in=projects,
            status='success'
        ).count()
        
        failed_deployments = Deployment.objects.filter(
            environment__project__in=projects,
            status='failed'
        ).count()
        
        active_environments = Environment.objects.filter(
            project__in=projects,
            is_active=True
        ).count()
        
        unresolved_alerts = MonitoringAlert.objects.filter(
            environment__project__in=projects,
            is_resolved=False
        ).count()
        
        # Recent deployments
        recent_deployments = Deployment.objects.filter(
            environment__project__in=projects
        ).select_related('environment', 'deployed_by').order_by('-created_at')[:10]
        
        recent_serializer = DeploymentListSerializer(recent_deployments, many=True)
        
        # Calculate success rate
        success_rate = (successful_deployments / total_deployments * 100) if total_deployments > 0 else 0
        
        return Response({
            'total_deployments': total_deployments,
            'successful_deployments': successful_deployments,
            'failed_deployments': failed_deployments,
            'success_rate': round(success_rate, 1),
            'active_environments': active_environments,
            'unresolved_alerts': unresolved_alerts,
            'recent_deployments': recent_serializer.data,
        })
    
    @action(detail=False, methods=['get'])
    def activity(self, request):
        """Get deployment activity over time."""
        user = request.user
        
        # Get deployments from last 30 days
        from datetime import timedelta
        thirty_days_ago = timezone.now() - timedelta(days=30)
        
        deployments = Deployment.objects.filter(
            environment__project__owner=user,
            created_at__gte=thirty_days_ago
        ).values('created_at__date').annotate(count=Count('id')).order_by('created_at__date')
        
        return Response(list(deployments)) 