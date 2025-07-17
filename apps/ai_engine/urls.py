"""
URL configuration for ai_engine app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from . import views

app_name = 'ai_engine'

# DRF Router
router = DefaultRouter()
router.register(r'providers', views.AIProviderViewSet, basename='providers')
router.register(r'models', views.AIModelViewSet, basename='models')
router.register(r'templates', views.PromptTemplateViewSet, basename='templates')
router.register(r'conversations', views.AIConversationViewSet, basename='conversations')
router.register(r'generations', views.CodeGenerationRequestViewSet, basename='generations')

urlpatterns = [
    # Router endpoints
    path('', include(router.urls)),
    
    # AI interaction endpoints
    path('chat/', views.ChatView.as_view(), name='chat'),
    path('generate-project/', views.ProjectGenerationView.as_view(), name='generate-project'),
    path('analyze-code/', views.CodeAnalysisView.as_view(), name='analyze-code'),
    
    # User settings and stats
    path('settings/', views.UserAISettingsView.as_view(), name='user-settings'),
    path('stats/', views.AIStatsView.as_view(), name='user-stats'),
] 