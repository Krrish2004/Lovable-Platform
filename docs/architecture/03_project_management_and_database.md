# Project Management & Database Design

## 🗄️ Database Schema Design

### Core Database Models

#### User Management Models
```python
# apps/users/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models
import uuid

class User(AbstractUser):
    """Extended user model with subscription and usage tracking"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    email = models.EmailField(unique=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    
    # Subscription fields
    subscription_tier = models.CharField(
        max_length=20,
        choices=[
            ('free', 'Free'),
            ('starter', 'Starter'),
            ('pro', 'Pro'),
            ('team', 'Team'),
            ('enterprise', 'Enterprise')
        ],
        default='free'
    )
    credits_remaining = models.IntegerField(default=100)
    monthly_usage = models.JSONField(default=dict)  # Track monthly API usage
    
    # Account status
    is_verified = models.BooleanField(default=False)
    last_active = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users'

class UserProfile(models.Model):
    """Extended user profile information"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(max_length=500, blank=True)
    location = models.CharField(max_length=100, blank=True)
    website = models.URLField(blank=True)
    github_username = models.CharField(max_length=100, blank=True)
    preferred_ai_provider = models.CharField(max_length=50, default='openai')
    
    # Preferences
    theme = models.CharField(
        max_length=10,
        choices=[('light', 'Light'), ('dark', 'Dark')],
        default='light'
    )
    notifications_enabled = models.BooleanField(default=True)
    
class Subscription(models.Model):
    """User subscription details"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscriptions')
    stripe_subscription_id = models.CharField(max_length=255, unique=True)
    tier = models.CharField(max_length=20)
    status = models.CharField(max_length=20)
    current_period_start = models.DateTimeField()
    current_period_end = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
```

#### Project Management Models
```python
# apps/projects/models.py
from django.db import models
from django.contrib.auth import get_user_model
from django.contrib.postgres.fields import ArrayField
import uuid
import json

User = get_user_model()

class ProjectTemplate(models.Model):
    """Predefined project templates"""
    name = models.CharField(max_length=100)
    description = models.TextField()
    category = models.CharField(max_length=50)
    template_data = models.JSONField()  # Stores file structure and initial content
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

class Project(models.Model):
    """Main project model"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='projects')
    
    # Project configuration
    framework = models.CharField(
        max_length=50,
        choices=[
            ('django', 'Django'),
            ('fastapi', 'FastAPI'),
            ('flask', 'Flask'),
            ('react', 'React'),
            ('nextjs', 'Next.js')
        ],
        default='django'
    )
    
    # Template and structure
    template = models.ForeignKey(ProjectTemplate, on_delete=models.SET_NULL, null=True, blank=True)
    file_structure = models.JSONField(default=dict)  # Current project structure
    dependencies = models.JSONField(default=list)    # Package dependencies
    
    # Version control
    github_repo_url = models.URLField(blank=True)
    github_repo_id = models.CharField(max_length=100, blank=True)
    last_sync_commit = models.CharField(max_length=40, blank=True)
    
    # Deployment
    deployment_url = models.URLField(blank=True)
    custom_domain = models.CharField(max_length=255, blank=True)
    
    # Status and metadata
    status = models.CharField(
        max_length=20,
        choices=[
            ('draft', 'Draft'),
            ('building', 'Building'),
            ('built', 'Built'),
            ('deployed', 'Deployed'),
            ('error', 'Error')
        ],
        default='draft'
    )
    
    is_public = models.BooleanField(default=False)
    tags = ArrayField(models.CharField(max_length=50), default=list)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_built_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'projects'
        ordering = ['-updated_at']
    
    def get_context(self):
        """Get project context for AI generation"""
        return {
            'name': self.name,
            'framework': self.framework,
            'dependencies': self.dependencies,
            'file_structure': self.file_structure,
            'description': self.description
        }

class ProjectFile(models.Model):
    """Individual files within a project"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='files')
    path = models.CharField(max_length=500)  # Relative file path
    content = models.TextField()
    language = models.CharField(max_length=50)
    size = models.IntegerField(default=0)  # File size in bytes
    
    # Version tracking
    version = models.IntegerField(default=1)
    previous_version = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True)
    
    # Metadata
    is_generated = models.BooleanField(default=False)  # Was this file AI-generated?
    generated_by = models.ForeignKey(
        'ai_engine.AIMessage', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'project_files'
        unique_together = ['project', 'path']

class ProjectCollaborator(models.Model):
    """Project collaboration and permissions"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='collaborators')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    
    role = models.CharField(
        max_length=20,
        choices=[
            ('owner', 'Owner'),
            ('admin', 'Admin'),
            ('editor', 'Editor'),
            ('viewer', 'Viewer')
        ]
    )
    
    permissions = models.JSONField(default=dict)  # Granular permissions
    invited_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='invitations_sent')
    invited_at = models.DateTimeField(auto_now_add=True)
    joined_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'project_collaborators'
        unique_together = ['project', 'user']

class ProjectBuild(models.Model):
    """Build and deployment history"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='builds')
    triggered_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    # Build information
    build_number = models.IntegerField()
    commit_hash = models.CharField(max_length=40, blank=True)
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('building', 'Building'),
            ('success', 'Success'),
            ('failed', 'Failed'),
            ('cancelled', 'Cancelled')
        ],
        default='pending'
    )
    
    # Build output
    build_logs = models.TextField(blank=True)
    error_message = models.TextField(blank=True)
    artifacts = models.JSONField(default=dict)  # Build artifacts info
    
    # Deployment
    deployment_url = models.URLField(blank=True)
    deployed_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'project_builds'
        ordering = ['-started_at']
```

### 🔧 Database Indexing Strategy

```python
# Database indexes for performance optimization
class Meta:
    indexes = [
        # User indexes
        models.Index(fields=['email']),
        models.Index(fields=['subscription_tier']),
        models.Index(fields=['last_active']),
        
        # Project indexes
        models.Index(fields=['user', 'status']),
        models.Index(fields=['framework']),
        models.Index(fields=['created_at']),
        models.Index(fields=['is_public']),
        
        # File indexes
        models.Index(fields=['project', 'path']),
        models.Index(fields=['language']),
        models.Index(fields=['is_generated']),
        
        # Collaboration indexes
        models.Index(fields=['project', 'role']),
        models.Index(fields=['user', 'role']),
        
        # Build indexes
        models.Index(fields=['project', 'status']),
        models.Index(fields=['started_at']),
        
        # AI conversation indexes
        models.Index(fields=['user', 'project']),
        models.Index(fields=['created_at']),
    ]
```

## 🚀 Project Management API Design

### RESTful API Endpoints

#### Project CRUD Operations
```python
# apps/projects/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'projects', views.ProjectViewSet)
router.register(r'templates', views.ProjectTemplateViewSet)

urlpatterns = [
    path('api/v1/', include(router.urls)),
    path('api/v1/projects/<uuid:project_id>/files/', views.ProjectFileListView.as_view()),
    path('api/v1/projects/<uuid:project_id>/collaborators/', views.CollaboratorListView.as_view()),
    path('api/v1/projects/<uuid:project_id>/builds/', views.BuildListView.as_view()),
    path('api/v1/projects/<uuid:project_id>/deploy/', views.DeployProjectView.as_view()),
]
```

#### Project ViewSet Implementation
```python
# apps/projects/views.py
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .models import Project, ProjectFile, ProjectCollaborator
from .serializers import ProjectSerializer, ProjectFileSerializer
from .services import ProjectService, GitHubService

class ProjectViewSet(viewsets.ModelViewSet):
    """Project CRUD operations"""
    serializer_class = ProjectSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Project.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        """Create new project with initial structure"""
        project = serializer.save(user=self.request.user)
        ProjectService.initialize_project(project)
    
    @action(detail=True, methods=['post'])
    def sync_with_github(self, request, pk=None):
        """Sync project with GitHub repository"""
        project = self.get_object()
        github_url = request.data.get('github_url')
        
        if not github_url:
            return Response(
                {'error': 'GitHub URL is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            result = GitHubService.sync_project(project, github_url)
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['post'])
    def build(self, request, pk=None):
        """Trigger project build"""
        project = self.get_object()
        
        # Queue build task
        from .tasks import build_project_async
        task = build_project_async.delay(project.id, request.user.id)
        
        return Response({
            'task_id': task.id,
            'status': 'Building project...'
        }, status=status.HTTP_202_ACCEPTED)
    
    @action(detail=True, methods=['get'])
    def file_structure(self, request, pk=None):
        """Get project file structure"""
        project = self.get_object()
        structure = ProjectService.get_file_structure(project)
        return Response(structure)
    
    @action(detail=True, methods=['post'])
    def create_file(self, request, pk=None):
        """Create new file in project"""
        project = self.get_object()
        path = request.data.get('path')
        content = request.data.get('content', '')
        language = request.data.get('language', 'python')
        
        if not path:
            return Response(
                {'error': 'File path is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        file_obj = ProjectService.create_file(project, path, content, language)
        serializer = ProjectFileSerializer(file_obj)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
```

#### Project Service Layer
```python
# apps/projects/services.py
import os
import json
from typing import Dict, List
from django.conf import settings
from .models import Project, ProjectFile, ProjectTemplate
from apps.common.file_utils import FileManager

class ProjectService:
    """Service layer for project operations"""
    
    @staticmethod
    def initialize_project(project: Project) -> None:
        """Initialize project with template structure"""
        if project.template:
            template_data = project.template.template_data
            ProjectService._create_from_template(project, template_data)
        else:
            ProjectService._create_default_structure(project)
    
    @staticmethod
    def _create_from_template(project: Project, template_data: Dict) -> None:
        """Create project from template"""
        for file_path, file_content in template_data.get('files', {}).items():
            ProjectFile.objects.create(
                project=project,
                path=file_path,
                content=file_content,
                language=FileManager.detect_language(file_path),
                is_generated=True
            )
        
        project.file_structure = template_data.get('structure', {})
        project.dependencies = template_data.get('dependencies', [])
        project.save()
    
    @staticmethod
    def _create_default_structure(project: Project) -> None:
        """Create default Django project structure"""
        default_files = {
            'manage.py': ProjectService._get_default_manage_py(),
            'requirements.txt': ProjectService._get_default_requirements(),
            'config/settings.py': ProjectService._get_default_settings(),
            'config/urls.py': ProjectService._get_default_urls(),
            'apps/__init__.py': '',
        }
        
        for file_path, content in default_files.items():
            ProjectFile.objects.create(
                project=project,
                path=file_path,
                content=content,
                language=FileManager.detect_language(file_path)
            )
    
    @staticmethod
    def get_file_structure(project: Project) -> Dict:
        """Get hierarchical file structure"""
        files = project.files.all()
        structure = {}
        
        for file in files:
            parts = file.path.split('/')
            current = structure
            
            for part in parts[:-1]:
                if part not in current:
                    current[part] = {}
                current = current[part]
            
            current[parts[-1]] = {
                'id': str(file.id),
                'size': file.size,
                'language': file.language,
                'updated_at': file.updated_at.isoformat()
            }
        
        return structure
    
    @staticmethod
    def create_file(project: Project, path: str, content: str, language: str) -> ProjectFile:
        """Create new file in project"""
        # Check if file already exists
        existing_file = project.files.filter(path=path).first()
        if existing_file:
            # Create new version
            existing_file.previous_version = existing_file
            existing_file.content = content
            existing_file.version += 1
            existing_file.save()
            return existing_file
        
        # Create new file
        return ProjectFile.objects.create(
            project=project,
            path=path,
            content=content,
            language=language,
            size=len(content.encode('utf-8'))
        )
```

This chunk covers the project management models, database design, and API structure. The next chunk will cover real-time collaboration and WebSocket implementation. 