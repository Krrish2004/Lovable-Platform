"""
URL configuration for projects app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from . import views

app_name = 'projects'

# Main router
router = DefaultRouter()
router.register(r'projects', views.ProjectViewSet, basename='projects')
router.register(r'templates', views.ProjectTemplateViewSet, basename='templates')

urlpatterns = [
    # Main API endpoints
    path('', include(router.urls)),
    
    # Custom endpoints
    path('my-projects/', views.MyProjectsView.as_view(), name='my-projects'),
    
    # Project-specific endpoints (nested manually)
    path('<uuid:project_pk>/files/', views.ProjectFileViewSet.as_view({
        'get': 'list',
        'post': 'create'
    }), name='project-files-list'),
    path('<uuid:project_pk>/files/<uuid:pk>/', views.ProjectFileViewSet.as_view({
        'get': 'retrieve',
        'put': 'update',
        'patch': 'partial_update',
        'delete': 'destroy'
    }), name='project-files-detail'),
    
    path('<uuid:project_pk>/collaborators/', views.ProjectCollaboratorViewSet.as_view({
        'get': 'list',
        'post': 'create'
    }), name='project-collaborators-list'),
    path('<uuid:project_pk>/collaborators/<uuid:pk>/', views.ProjectCollaboratorViewSet.as_view({
        'get': 'retrieve',
        'put': 'update',
        'patch': 'partial_update',
        'delete': 'destroy'
    }), name='project-collaborators-detail'),
    
    path('<uuid:project_pk>/settings/', views.ProjectSettingsView.as_view(), name='project-settings'),
    
    # Version Control endpoints
    # Branches
    path('<uuid:project_pk>/branches/', views.ProjectBranchViewSet.as_view({
        'get': 'list',
        'post': 'create'
    }), name='project-branches-list'),
    path('<uuid:project_pk>/branches/<uuid:pk>/', views.ProjectBranchViewSet.as_view({
        'get': 'retrieve',
        'put': 'update',
        'patch': 'partial_update',
        'delete': 'destroy'
    }), name='project-branches-detail'),
    path('<uuid:project_pk>/branches/<uuid:pk>/set-default/', views.ProjectBranchViewSet.as_view({
        'post': 'set_default'
    }), name='project-branches-set-default'),
    path('<uuid:project_pk>/branches/<uuid:pk>/protect/', views.ProjectBranchViewSet.as_view({
        'post': 'protect'
    }), name='project-branches-protect'),
    
    # Commits
    path('<uuid:project_pk>/commits/', views.ProjectCommitViewSet.as_view({
        'get': 'list',
        'post': 'create'
    }), name='project-commits-list'),
    path('<uuid:project_pk>/commits/<uuid:pk>/', views.ProjectCommitViewSet.as_view({
        'get': 'retrieve'
    }), name='project-commits-detail'),
    path('<uuid:project_pk>/commits/<uuid:pk>/diff/', views.ProjectCommitViewSet.as_view({
        'get': 'diff'
    }), name='project-commits-diff'),
    
    # Tags
    path('<uuid:project_pk>/tags/', views.ProjectTagViewSet.as_view({
        'get': 'list',
        'post': 'create'
    }), name='project-tags-list'),
    path('<uuid:project_pk>/tags/<uuid:pk>/', views.ProjectTagViewSet.as_view({
        'get': 'retrieve',
        'put': 'update',
        'patch': 'partial_update',
        'delete': 'destroy'
    }), name='project-tags-detail'),
    
    # Pull Requests
    path('<uuid:project_pk>/pull-requests/', views.ProjectPullRequestViewSet.as_view({
        'get': 'list',
        'post': 'create'
    }), name='project-pull-requests-list'),
    path('<uuid:project_pk>/pull-requests/<uuid:pk>/', views.ProjectPullRequestViewSet.as_view({
        'get': 'retrieve',
        'put': 'update',
        'patch': 'partial_update',
        'delete': 'destroy'
    }), name='project-pull-requests-detail'),
    path('<uuid:project_pk>/pull-requests/<uuid:pk>/merge/', views.ProjectPullRequestViewSet.as_view({
        'post': 'merge'
    }), name='project-pull-requests-merge'),
    path('<uuid:project_pk>/pull-requests/<uuid:pk>/close/', views.ProjectPullRequestViewSet.as_view({
        'post': 'close'
    }), name='project-pull-requests-close'),
    
    # File Versions
    path('<uuid:project_pk>/file-versions/', views.ProjectFileVersionViewSet.as_view({
        'get': 'list'
    }), name='project-file-versions-list'),
    path('<uuid:project_pk>/file-versions/<uuid:pk>/', views.ProjectFileVersionViewSet.as_view({
        'get': 'retrieve'
    }), name='project-file-versions-detail'),
    
    # Git Operations
    path('<uuid:project_id>/git/status/', views.GitStatusView.as_view(), name='git-status'),
    path('<uuid:project_id>/git/create-branch/', views.CreateBranchView.as_view(), name='git-create-branch'),
] 