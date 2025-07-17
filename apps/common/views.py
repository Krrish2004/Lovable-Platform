"""
Common views for health checks and utilities.
"""

from django.http import JsonResponse
from django.shortcuts import render
from django.db import connection
from django.utils import timezone
import os

def health_check(request):
    """Health check endpoint for monitoring."""
    try:
        # Test database connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        db_status = "connected"
    except Exception:
        db_status = "disconnected"
    
    return JsonResponse({
        'status': 'healthy',
        'timestamp': timezone.now().isoformat(),
        'debug': os.environ.get('DEBUG', 'False').lower() == 'true',
        'version': '1.0.0',
        'database': db_status
    })

def readiness_check(request):
    """Readiness check for Kubernetes deployments."""
    return JsonResponse({
        'status': 'ready',
        'timestamp': timezone.now().isoformat()
    })

def liveness_check(request):
    """Liveness check for Kubernetes deployments."""
    return JsonResponse({
        'status': 'alive',
        'timestamp': timezone.now().isoformat()
    })

def homepage(request):
    """Homepage with API overview."""
    return JsonResponse({
        'message': 'Welcome to YoSite - AI-Powered Development Platform!',
        'project': 'YoSite',
        'version': '1.0.0',
        'timestamp': timezone.now().isoformat(),
        'endpoints': {
            'authentication': '/api/v1/auth/',
            'projects': '/api/v1/projects/',
            'ai_engine': '/api/v1/ai/',
            'collaboration': '/api/v1/collaboration/',
            'deployment': '/api/v1/deployment/',
            'documentation': '/api/docs/',
            'health': '/health/',
            'admin': '/admin/'
        },
        'features': [
            'AI-powered development assistance',
            'Real-time collaboration',
            'Multi-cloud deployment',
            'Project management',
            'User authentication'
        ]
    }) 