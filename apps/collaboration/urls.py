"""
URL configuration for collaboration app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'collaboration'

# DRF Router for viewsets
router = DefaultRouter()
router.register(r'sessions', views.CollaborationSessionViewSet, basename='session')
router.register(r'participants', views.SessionParticipantViewSet, basename='participant')
router.register(r'locks', views.DocumentLockViewSet, basename='lock')
router.register(r'cursors', views.LiveCursorViewSet, basename='cursor')
router.register(r'events', views.CollaborationEventViewSet, basename='event')
router.register(r'chat', views.ChatMessageViewSet, basename='chat')
router.register(r'comments', views.SharedCommentViewSet, basename='comment')

urlpatterns = [
    # API endpoints
    path('', include(router.urls)),
    
    # Custom endpoints
    path('presence/', views.UserPresenceView.as_view(), name='user-presence'),
    
    # WebSocket endpoint (defined in routing.py)
    # ws/collaboration/<session_id>/ - handled by Django Channels
] 