"""
URL configuration for users app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from . import views

app_name = 'users'

# DRF Router for viewsets
router = DefaultRouter()
router.register(r'profile', views.UserProfileViewSet, basename='profile')
router.register(r'api-keys', views.APIKeyViewSet, basename='api-keys')

urlpatterns = [
    # Authentication endpoints
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('refresh/', views.RefreshTokenView.as_view(), name='refresh'),
    
    # User management
    path('me/', views.CurrentUserView.as_view(), name='current-user'),
    path('me/update/', views.UpdateUserView.as_view(), name='update-user'),
    path('me/change-password/', views.ChangePasswordView.as_view(), name='change-password'),
    
    # Django Allauth URLs (for social auth)
    path('social/', include('allauth.urls')),
    
    # DRF Router URLs
    path('', include(router.urls)),
] 