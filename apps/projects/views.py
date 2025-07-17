"""
Views for projects app.
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.utils import timezone

from .models import (
    Project, ProjectFile, ProjectSettings,
    ProjectCollaborator, ProjectTemplate,
    ProjectBranch, ProjectCommit, ProjectTag,
    ProjectPullRequest, ProjectFileVersion
)
from .serializers import (
    ProjectListSerializer, ProjectDetailSerializer,
    ProjectCreateSerializer, ProjectUpdateSerializer,
    ProjectFileSerializer, ProjectSettingsSerializer,
    ProjectCollaboratorSerializer, ProjectTemplateSerializer,
    FileCreateSerializer, FileUpdateSerializer,
    ProjectBranchSerializer, ProjectCommitSerializer,
    ProjectTagSerializer, ProjectPullRequestSerializer,
    ProjectFileVersionSerializer, CommitCreateSerializer,
    BranchCreateSerializer, FileDiffSerializer
)
from .permissions import IsProjectOwnerOrCollaborator, IsProjectOwner


class ProjectViewSet(viewsets.ModelViewSet):
    """ViewSet for managing projects"""
    
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['project_type', 'visibility', 'status', 'framework', 'language']
    search_fields = ['name', 'description']
    ordering_fields = ['created_at', 'updated_at', 'name', 'star_count']
    ordering = ['-updated_at']
    
    def get_queryset(self):
        """Get projects based on user permissions"""
        user = self.request.user
        
        # Owners can see their own projects
        owned_projects = Project.objects.filter(owner=user)
        
        # Collaborators can see projects they collaborate on
        collaborated_projects = Project.objects.filter(
            collaborators__user=user
        )
        
        # Public projects are visible to all
        public_projects = Project.objects.filter(visibility='public')
        
        # Combine all querysets
        return (owned_projects | collaborated_projects | public_projects).distinct()
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'list':
            return ProjectListSerializer
        elif self.action == 'create':
            return ProjectCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ProjectUpdateSerializer
        else:
            return ProjectDetailSerializer
    
    def get_permissions(self):
        """Get permissions based on action"""
        if self.action in ['create', 'list']:
            return [IsAuthenticated()]
        elif self.action in ['retrieve']:
            return [IsProjectOwnerOrCollaborator()]
        else:
            return [IsProjectOwner()]
    
    @action(detail=True, methods=['post'])
    def star(self, request, pk=None):
        """Star/unstar a project"""
        project = self.get_object()
        
        # This would typically be implemented with a separate Star model
        # For now, just increment/decrement the star count
        if hasattr(request.user, '_starred_projects'):
            if project.id in request.user._starred_projects:
                project.star_count = max(0, project.star_count - 1)
                request.user._starred_projects.remove(project.id)
                starred = False
            else:
                project.star_count += 1
                request.user._starred_projects.add(project.id)
                starred = True
        else:
            request.user._starred_projects = {project.id}
            project.star_count += 1
            starred = True
        
        project.save()
        
        return Response({
            'starred': starred,
            'star_count': project.star_count
        })
    
    @action(detail=True, methods=['post'])
    def fork(self, request, pk=None):
        """Fork a project"""
        original_project = self.get_object()
        
        # Create a new project based on the original
        forked_project = Project.objects.create(
            owner=request.user,
            name=f"{original_project.name} (Fork)",
            description=original_project.description,
            project_type=original_project.project_type,
            framework=original_project.framework,
            language=original_project.language,
            visibility='private',
            slug=f"{original_project.slug}-fork-{request.user.username}",
        )
        
        # Copy files
        for file in original_project.files.all():
            ProjectFile.objects.create(
                project=forked_project,
                name=file.name,
                path=file.path,
                file_type=file.file_type,
                content=file.content,
                mime_type=file.mime_type,
                parent=file.parent,
                is_main_file=file.is_main_file,
            )
        
        # Copy settings
        original_settings = original_project.settings
        ProjectSettings.objects.create(
            project=forked_project,
            package_manager=original_settings.package_manager,
            node_version=original_settings.node_version,
            build_command=original_settings.build_command,
            dev_command=original_settings.dev_command,
            install_command=original_settings.install_command,
        )
        
        # Update fork count
        original_project.fork_count += 1
        original_project.save()
        
        serializer = ProjectDetailSerializer(forked_project)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['get'])
    def files(self, request, pk=None):
        """Get project files"""
        project = self.get_object()
        files = project.files.all()
        serializer = ProjectFileSerializer(files, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def project_settings(self, request, pk=None):
        """Get project settings"""
        project = self.get_object()
        serializer = ProjectSettingsSerializer(project.settings)
        return Response(serializer.data)


class ProjectFileViewSet(viewsets.ModelViewSet):
    """ViewSet for managing project files"""
    
    serializer_class = ProjectFileSerializer
    permission_classes = [IsProjectOwnerOrCollaborator]
    
    def get_queryset(self):
        """Get files for a specific project"""
        project_pk = self.kwargs.get('project_pk')
        if project_pk:
            return ProjectFile.objects.filter(project_id=project_pk)
        return ProjectFile.objects.none()
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'create':
            return FileCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return FileUpdateSerializer
        else:
            return ProjectFileSerializer
    
    def get_serializer_context(self):
        """Add project to serializer context"""
        context = super().get_serializer_context()
        project_pk = self.kwargs.get('project_pk')
        if project_pk:
            context['project'] = get_object_or_404(Project, pk=project_pk)
        return context


class ProjectTemplateViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for project templates"""
    
    queryset = ProjectTemplate.objects.all()
    serializer_class = ProjectTemplateSerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['category', 'framework', 'language', 'is_featured', 'is_official']
    search_fields = ['name', 'description', 'tags']
    ordering_fields = ['created_at', 'use_count', 'name']
    ordering = ['-is_featured', '-use_count']
    
    @action(detail=True, methods=['post'])
    def use_template(self, request, pk=None):
        """Create a new project from a template"""
        if not request.user.is_authenticated:
            return Response(
                {'error': 'Authentication required'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        template = self.get_object()
        project_data = request.data
        
        # Create project from template
        project = Project.objects.create(
            owner=request.user,
            name=project_data.get('name', f"Project from {template.name}"),
            description=project_data.get('description', template.description),
            project_type=project_data.get('project_type', 'web'),
            framework=template.framework,
            language=template.language,
            visibility=project_data.get('visibility', 'private'),
            slug=f"{template.name.lower().replace(' ', '-')}-{request.user.username}",
        )
        
        # Create files from template structure
        self._create_files_from_structure(project, template.file_structure)
        
        # Create default settings
        ProjectSettings.objects.create(project=project)
        
        # Update template usage count
        template.use_count += 1
        template.save()
        
        serializer = ProjectDetailSerializer(project)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    def _create_files_from_structure(self, project, file_structure, parent=None, base_path=""):
        """Recursively create files from template structure"""
        for item_name, item_data in file_structure.items():
            current_path = f"{base_path}/{item_name}" if base_path else item_name
            
            if isinstance(item_data, dict) and 'type' in item_data:
                if item_data['type'] == 'directory':
                    # Create directory
                    directory = ProjectFile.objects.create(
                        project=project,
                        name=item_name,
                        path=current_path,
                        file_type='directory',
                        parent=parent,
                    )
                    
                    # Recursively create children
                    if 'children' in item_data:
                        self._create_files_from_structure(
                            project, item_data['children'], directory, current_path
                        )
                
                elif item_data['type'] == 'file':
                    # Create file
                    ProjectFile.objects.create(
                        project=project,
                        name=item_name,
                        path=current_path,
                        file_type='file',
                        content=item_data.get('content', ''),
                        mime_type=item_data.get('mime_type', 'text/plain'),
                        parent=parent,
                        is_main_file=item_data.get('is_main', False),
                    )


class ProjectCollaboratorViewSet(viewsets.ModelViewSet):
    """ViewSet for managing project collaborators"""
    
    serializer_class = ProjectCollaboratorSerializer
    permission_classes = [IsProjectOwner]
    
    def get_queryset(self):
        """Get collaborators for a specific project"""
        project_pk = self.kwargs.get('project_pk')
        if project_pk:
            return ProjectCollaborator.objects.filter(project_id=project_pk)
        return ProjectCollaborator.objects.none()
    
    def perform_create(self, serializer):
        """Add project context when creating collaborator"""
        project_pk = self.kwargs.get('project_pk')
        project = get_object_or_404(Project, pk=project_pk)
        serializer.save(project=project)


class ProjectSettingsView(APIView):
    """View for managing project settings"""
    
    permission_classes = [IsProjectOwner]
    
    def get(self, request, project_pk):
        """Get project settings"""
        project = get_object_or_404(Project, pk=project_pk)
        self.check_object_permissions(request, project)
        
        serializer = ProjectSettingsSerializer(project.settings)
        return Response(serializer.data)
    
    def patch(self, request, project_pk):
        """Update project settings"""
        project = get_object_or_404(Project, pk=project_pk)
        self.check_object_permissions(request, project)
        
        serializer = ProjectSettingsSerializer(
            project.settings, 
            data=request.data, 
            partial=True
        )
        
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class MyProjectsView(APIView):
    """View for getting current user's projects"""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get current user's projects"""
        projects = Project.objects.filter(owner=request.user).order_by('-updated_at')
        serializer = ProjectListSerializer(projects, many=True)
        return Response(serializer.data) 


# Version Control ViewSets

class ProjectBranchViewSet(viewsets.ModelViewSet):
    """ViewSet for managing project branches"""
    
    serializer_class = ProjectBranchSerializer
    permission_classes = [IsAuthenticated, IsProjectOwnerOrCollaborator]
    
    def get_queryset(self):
        project_id = self.kwargs.get('project_pk')
        return ProjectBranch.objects.filter(project_id=project_id).order_by('-updated_at')
    
    def perform_create(self, serializer):
        project_id = self.kwargs.get('project_pk')
        project = get_object_or_404(Project, id=project_id)
        serializer.save(project=project, created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def set_default(self, request, project_pk=None, pk=None):
        """Set this branch as the default branch"""
        branch = self.get_object()
        
        # Remove default from other branches
        ProjectBranch.objects.filter(project_id=project_pk, is_default=True).update(is_default=False)
        
        # Set this branch as default
        branch.is_default = True
        branch.save()
        
        return Response({'status': 'default branch set'})
    
    @action(detail=True, methods=['post'])
    def protect(self, request, project_pk=None, pk=None):
        """Protect/unprotect a branch"""
        branch = self.get_object()
        protect = request.data.get('protect', True)
        branch.is_protected = protect
        branch.save()
        
        status_msg = 'protected' if protect else 'unprotected'
        return Response({'status': f'branch {status_msg}'})


class ProjectCommitViewSet(viewsets.ModelViewSet):
    """ViewSet for managing project commits"""
    
    serializer_class = ProjectCommitSerializer
    permission_classes = [IsAuthenticated, IsProjectOwnerOrCollaborator]
    http_method_names = ['get', 'post', 'head', 'options']
    
    def get_queryset(self):
        project_id = self.kwargs.get('project_pk')
        branch_id = self.request.query_params.get('branch')
        
        queryset = ProjectCommit.objects.filter(project_id=project_id)
        
        if branch_id:
            queryset = queryset.filter(branch_id=branch_id)
        
        return queryset.order_by('-created_at')
    
    def get_serializer_class(self):
        if self.action == 'create':
            return CommitCreateSerializer
        return ProjectCommitSerializer
    
    def create(self, request, project_pk=None):
        """Create a new commit"""
        serializer = CommitCreateSerializer(data=request.data)
        if serializer.is_valid():
            project = get_object_or_404(Project, id=project_pk)
            branch = get_object_or_404(ProjectBranch, id=serializer.validated_data['branch'])
            
            # Generate commit hash
            import hashlib
            import uuid
            hash_input = f"{uuid.uuid4()}{request.user.id}{serializer.validated_data['message']}"
            commit_hash = hashlib.sha1(hash_input.encode()).hexdigest()
            
            # Calculate file change statistics
            file_changes = serializer.validated_data['file_changes']
            additions = sum(change.get('additions', 0) for change in file_changes.values())
            deletions = sum(change.get('deletions', 0) for change in file_changes.values())
            files_changed = len(file_changes)
            
            # Create commit
            commit = ProjectCommit.objects.create(
                project=project,
                branch=branch,
                author=request.user,
                message=serializer.validated_data['message'],
                description=serializer.validated_data.get('description', ''),
                hash=commit_hash,
                file_changes=file_changes,
                additions=additions,
                deletions=deletions,
                files_changed=files_changed
            )
            
            # Update branch head
            branch.head_commit = commit
            branch.save()
            
            # Create file versions
            for file_path, change_data in file_changes.items():
                try:
                    project_file = ProjectFile.objects.get(project=project, path=file_path)
                    ProjectFileVersion.objects.create(
                        file=project_file,
                        commit=commit,
                        content=change_data.get('content', ''),
                        content_hash=hashlib.sha256(change_data.get('content', '').encode()).hexdigest(),
                        size=len(change_data.get('content', '')),
                        change_type=change_data.get('change_type', 'modified'),
                        lines_added=change_data.get('additions', 0),
                        lines_deleted=change_data.get('deletions', 0)
                    )
                except ProjectFile.DoesNotExist:
                    continue
            
            response_serializer = ProjectCommitSerializer(commit)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['get'])
    def diff(self, request, project_pk=None, pk=None):
        """Get diff for a specific commit"""
        commit = self.get_object()
        file_versions = ProjectFileVersion.objects.filter(commit=commit)
        
        diffs = []
        for version in file_versions:
            # Get previous version for comparison
            previous_version = ProjectFileVersion.objects.filter(
                file=version.file,
                created_at__lt=version.created_at
            ).order_by('-created_at').first()
            
            old_content = previous_version.content if previous_version else ''
            
            diffs.append({
                'file_path': version.file.path,
                'change_type': version.change_type,
                'old_content': old_content,
                'new_content': version.content,
                'lines_added': version.lines_added,
                'lines_deleted': version.lines_deleted
            })
        
        return Response({'diffs': diffs})


class ProjectTagViewSet(viewsets.ModelViewSet):
    """ViewSet for managing project tags"""
    
    serializer_class = ProjectTagSerializer
    permission_classes = [IsAuthenticated, IsProjectOwnerOrCollaborator]
    
    def get_queryset(self):
        project_id = self.kwargs.get('project_pk')
        return ProjectTag.objects.filter(project_id=project_id).order_by('-created_at')
    
    def perform_create(self, serializer):
        project_id = self.kwargs.get('project_pk')
        project = get_object_or_404(Project, id=project_id)
        serializer.save(project=project, created_by=self.request.user)


class ProjectPullRequestViewSet(viewsets.ModelViewSet):
    """ViewSet for managing pull requests"""
    
    serializer_class = ProjectPullRequestSerializer
    permission_classes = [IsAuthenticated, IsProjectOwnerOrCollaborator]
    
    def get_queryset(self):
        project_id = self.kwargs.get('project_pk')
        return ProjectPullRequest.objects.filter(project_id=project_id).order_by('-created_at')
    
    def perform_create(self, serializer):
        project_id = self.kwargs.get('project_pk')
        project = get_object_or_404(Project, id=project_id)
        serializer.save(project=project, author=self.request.user)
    
    @action(detail=True, methods=['post'])
    def merge(self, request, project_pk=None, pk=None):
        """Merge a pull request"""
        pr = self.get_object()
        
        if pr.status != 'open':
            return Response({'error': 'Pull request is not open'}, status=status.HTTP_400_BAD_REQUEST)
        
        if pr.has_conflicts:
            return Response({'error': 'Pull request has conflicts'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Create merge commit
        merge_message = f"Merge pull request #{pr.pk}: {pr.title}"
        import hashlib
        import uuid
        hash_input = f"{uuid.uuid4()}{request.user.id}{merge_message}"
        merge_hash = hashlib.sha1(hash_input.encode()).hexdigest()
        
        merge_commit = ProjectCommit.objects.create(
            project=pr.project,
            branch=pr.target_branch,
            author=request.user,
            message=merge_message,
            description=f"Merged {pr.source_branch.name} into {pr.target_branch.name}",
            hash=merge_hash,
            file_changes={},
            additions=0,
            deletions=0,
            files_changed=0
        )
        
        # Add parent commits
        if pr.source_branch.head_commit:
            merge_commit.parent_commits.add(pr.source_branch.head_commit)
        if pr.target_branch.head_commit:
            merge_commit.parent_commits.add(pr.target_branch.head_commit)
        
        # Update PR
        pr.status = 'merged'
        pr.merge_commit = merge_commit
        pr.merged_by = request.user
        pr.merged_at = timezone.now()
        pr.save()
        
        # Update target branch head
        pr.target_branch.head_commit = merge_commit
        pr.target_branch.save()
        
        return Response({'status': 'merged', 'merge_commit': merge_commit.hash})
    
    @action(detail=True, methods=['post'])
    def close(self, request, project_pk=None, pk=None):
        """Close a pull request without merging"""
        pr = self.get_object()
        pr.status = 'closed'
        pr.save()
        
        return Response({'status': 'closed'})


class ProjectFileVersionViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing file versions"""
    
    serializer_class = ProjectFileVersionSerializer
    permission_classes = [IsAuthenticated, IsProjectOwnerOrCollaborator]
    
    def get_queryset(self):
        project_id = self.kwargs.get('project_pk')
        file_id = self.request.query_params.get('file')
        
        queryset = ProjectFileVersion.objects.filter(commit__project_id=project_id)
        
        if file_id:
            queryset = queryset.filter(file_id=file_id)
        
        return queryset.order_by('-created_at')


# Git Operations API Views

class GitStatusView(APIView):
    """Get git status for a project"""
    
    permission_classes = [IsAuthenticated, IsProjectOwnerOrCollaborator]
    
    def get(self, request, project_id):
        """Get current git status"""
        project = get_object_or_404(Project, id=project_id)
        
        # Get default branch
        default_branch = project.branches.filter(is_default=True).first()
        
        # Get recent commits
        recent_commits = ProjectCommit.objects.filter(
            project=project
        ).order_by('-created_at')[:10]
        
        # Get all branches
        branches = project.branches.all()
        
        # Get open pull requests
        open_prs = project.pull_requests.filter(status='open')
        
        data = {
            'project': project.name,
            'default_branch': ProjectBranchSerializer(default_branch).data if default_branch else None,
            'branches': ProjectBranchSerializer(branches, many=True).data,
            'recent_commits': ProjectCommitSerializer(recent_commits, many=True).data,
            'open_pull_requests': ProjectPullRequestSerializer(open_prs, many=True).data,
            'total_commits': project.commits.count(),
            'total_branches': branches.count(),
        }
        
        return Response(data)


class CreateBranchView(APIView):
    """Create a new branch"""
    
    permission_classes = [IsAuthenticated, IsProjectOwnerOrCollaborator]
    
    def post(self, request, project_id):
        """Create a new branch"""
        serializer = BranchCreateSerializer(data=request.data)
        if serializer.is_valid():
            project = get_object_or_404(Project, id=project_id)
            
            # Get source branch
            source_branch_id = serializer.validated_data.get('source_branch')
            if source_branch_id:
                source_branch = get_object_or_404(ProjectBranch, id=source_branch_id, project=project)
                head_commit = source_branch.head_commit
            else:
                # Use default branch
                default_branch = project.branches.filter(is_default=True).first()
                head_commit = default_branch.head_commit if default_branch else None
            
            # Create new branch
            branch = ProjectBranch.objects.create(
                project=project,
                name=serializer.validated_data['name'],
                description=serializer.validated_data.get('description', ''),
                created_by=request.user,
                head_commit=head_commit
            )
            
            response_serializer = ProjectBranchSerializer(branch)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST) 