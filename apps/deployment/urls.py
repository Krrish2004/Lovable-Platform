"""
URL configuration for deployment app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'deployment'

# DRF Router for viewsets
router = DefaultRouter()
router.register(r'environments', views.EnvironmentViewSet, basename='environment')
router.register(r'configs', views.DeploymentConfigViewSet, basename='config')
router.register(r'deployments', views.DeploymentViewSet, basename='deployment')
router.register(r'cache', views.BuildCacheViewSet, basename='cache')
router.register(r'alerts', views.MonitoringAlertViewSet, basename='alert')
router.register(r'hooks', views.DeploymentHookViewSet, basename='hook')
router.register(r'logs', views.DeploymentLogViewSet, basename='log')
router.register(r'stats', views.DeploymentStatsView, basename='stats')

urlpatterns = [
    # API endpoints
    path('', include(router.urls)),
] 