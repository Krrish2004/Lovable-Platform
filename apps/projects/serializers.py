"""
Serializers for projects app.
"""

from rest_framework import serializers
from django.utils.text import slugify
from django.contrib.auth import get_user_model

from .models import (
    Project, ProjectFile, ProjectSettings, 
    ProjectCollaborator, ProjectTemplate,
    ProjectBranch, ProjectCommit, ProjectTag,
    ProjectPullRequest, ProjectFileVersion
)

User = get_user_model()


class ProjectFileSerializer(serializers.ModelSerializer):
    """Serializer for ProjectFile model"""
    
    class Meta:
        model = ProjectFile
        fields = [
            'id', 'name', 'path', 'file_type', 'content', 
            'mime_type', 'size', 'is_main_file', 'is_generated',
            'parent', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'size']
    
    def validate_path(self, value):
        """Ensure path is valid"""
        if not value or value.startswith('/'):
            raise serializers.ValidationError("Path cannot be empty or start with '/'")
        return value


class ProjectSettingsSerializer(serializers.ModelSerializer):
    """Serializer for ProjectSettings model"""
    
    class Meta:
        model = ProjectSettings
        fields = [
            'id', 'package_manager', 'node_version', 'build_command',
            'dev_command', 'install_command', 'env_vars', 'auto_deploy',
            'deploy_on_push', 'preview_deployments', 'allow_forks',
            'allow_comments', 'require_approval', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ProjectCollaboratorSerializer(serializers.ModelSerializer):
    """Serializer for ProjectCollaborator model"""
    
    user_details = serializers.SerializerMethodField()
    
    class Meta:
        model = ProjectCollaborator
        fields = [
            'id', 'user', 'user_details', 'role', 'can_edit_files',
            'can_manage_settings', 'can_invite_others', 'can_deploy',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_user_details(self, obj):
        """Get basic user information"""
        return {
            'id': str(obj.user.id),
            'username': obj.user.username,
            'email': obj.user.email,
            'avatar': obj.user.avatar.url if obj.user.avatar else None,
        }


class ProjectListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for project lists"""
    
    owner_username = serializers.CharField(source='owner.username', read_only=True)
    collaborator_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Project
        fields = [
            'id', 'name', 'description', 'slug', 'project_type',
            'visibility', 'status', 'framework', 'language',
            'is_featured', 'is_template', 'fork_count', 'star_count',
            'file_count', 'owner_username', 'collaborator_count',
            'deploy_url', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'slug', 'fork_count', 'star_count', 'file_count',
            'owner_username', 'collaborator_count', 'created_at', 'updated_at'
        ]
    
    def get_collaborator_count(self, obj):
        """Get number of collaborators"""
        return obj.collaborators.count()


class ProjectDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for project details"""
    
    owner_details = serializers.SerializerMethodField()
    settings = ProjectSettingsSerializer(read_only=True)
    collaborators = ProjectCollaboratorSerializer(many=True, read_only=True)
    files = ProjectFileSerializer(many=True, read_only=True)
    recent_files = serializers.SerializerMethodField()
    
    class Meta:
        model = Project
        fields = [
            'id', 'name', 'description', 'slug', 'project_type',
            'visibility', 'status', 'framework', 'language',
            'is_featured', 'is_template', 'fork_count', 'star_count',
            'github_repo', 'github_branch', 'deploy_url',
            'ai_prompt', 'ai_model', 'generation_metadata',
            'owner_details', 'settings', 'collaborators', 'files',
            'recent_files', 'file_count', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'slug', 'fork_count', 'star_count', 'file_count',
            'owner_details', 'files', 'recent_files', 'created_at', 'updated_at'
        ]
    
    def get_owner_details(self, obj):
        """Get owner information"""
        return {
            'id': str(obj.owner.id),
            'username': obj.owner.username,
            'email': obj.owner.email,
            'avatar': obj.owner.avatar.url if obj.owner.avatar else None,
        }
    
    def get_recent_files(self, obj):
        """Get recently modified files"""
        recent_files = obj.files.filter(file_type='file').order_by('-updated_at')[:5]
        return ProjectFileSerializer(recent_files, many=True).data


class ProjectCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new projects"""
    
    class Meta:
        model = Project
        fields = [
            'name', 'description', 'project_type', 'visibility',
            'framework', 'language', 'ai_prompt', 'ai_model'
        ]
    
    def validate_name(self, value):
        """Validate project name"""
        if len(value.strip()) < 3:
            raise serializers.ValidationError("Project name must be at least 3 characters long")
        return value.strip()
    
    def create(self, validated_data):
        """Create project with generated slug"""
        validated_data['owner'] = self.context['request'].user
        validated_data['slug'] = self._generate_unique_slug(validated_data['name'])
        
        project = Project.objects.create(**validated_data)
        
        # Create default project settings
        ProjectSettings.objects.create(project=project)
        
        return project
    
    def _generate_unique_slug(self, name):
        """Generate unique slug for project"""
        base_slug = slugify(name)
        slug = base_slug
        counter = 1
        
        while Project.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1
        
        return slug


class ProjectUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating projects"""
    
    class Meta:
        model = Project
        fields = [
            'name', 'description', 'visibility', 'framework',
            'language', 'github_repo', 'github_branch'
        ]
    
    def validate_name(self, value):
        """Validate project name"""
        if len(value.strip()) < 3:
            raise serializers.ValidationError("Project name must be at least 3 characters long")
        return value.strip()


class ProjectTemplateSerializer(serializers.ModelSerializer):
    """Serializer for ProjectTemplate model"""
    
    creator_details = serializers.SerializerMethodField()
    
    class Meta:
        model = ProjectTemplate
        fields = [
            'id', 'name', 'description', 'category', 'tags',
            'framework', 'language', 'file_structure', 'use_count',
            'is_featured', 'is_official', 'creator_details',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'use_count', 'creator_details', 'created_at', 'updated_at'
        ]
    
    def get_creator_details(self, obj):
        """Get template creator information"""
        return {
            'id': str(obj.creator.id),
            'username': obj.creator.username,
        }


class FileCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new files"""
    
    class Meta:
        model = ProjectFile
        fields = ['name', 'path', 'file_type', 'content', 'parent']
    
    def validate(self, attrs):
        """Validate file creation data"""
        project = self.context.get('project')
        if not project:
            raise serializers.ValidationError("Project context is required")
        
        # Check if file already exists
        if ProjectFile.objects.filter(project=project, path=attrs['path']).exists():
            raise serializers.ValidationError("A file with this path already exists")
        
        return attrs
    
    def create(self, validated_data):
        """Create file with project context"""
        validated_data['project'] = self.context['project']
        validated_data['size'] = len(validated_data.get('content', ''))
        return super().create(validated_data)


class FileUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating files"""
    
    class Meta:
        model = ProjectFile
        fields = ['name', 'content', 'is_main_file']
    
    def update(self, instance, validated_data):
        """Update file and recalculate size"""
        if 'content' in validated_data:
            validated_data['size'] = len(validated_data['content'])
        return super().update(instance, validated_data) 


# Version Control Serializers

class ProjectBranchSerializer(serializers.ModelSerializer):
    """Serializer for ProjectBranch model"""
    
    head_commit = serializers.SerializerMethodField()
    commit_count = serializers.SerializerMethodField()
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = ProjectBranch
        fields = [
            'id', 'name', 'description', 'is_default', 'is_protected',
            'head_commit', 'commit_count', 'created_by', 'created_by_username',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'head_commit', 'commit_count', 'created_at', 'updated_at']
    
    def get_head_commit(self, obj):
        if obj.head_commit:
            return {
                'id': obj.head_commit.id,
                'hash': obj.head_commit.short_hash,
                'message': obj.head_commit.message,
                'author': obj.head_commit.author.username,
                'created_at': obj.head_commit.created_at
            }
        return None
    
    def get_commit_count(self, obj):
        return obj.commits.count()


class ProjectCommitSerializer(serializers.ModelSerializer):
    """Serializer for ProjectCommit model"""
    
    author_username = serializers.CharField(source='author.username', read_only=True)
    branch_name = serializers.CharField(source='branch.name', read_only=True)
    short_hash = serializers.CharField(read_only=True)
    parent_hashes = serializers.SerializerMethodField()
    
    class Meta:
        model = ProjectCommit
        fields = [
            'id', 'hash', 'short_hash', 'message', 'description',
            'author', 'author_username', 'branch', 'branch_name',
            'file_changes', 'additions', 'deletions', 'files_changed',
            'parent_hashes', 'created_at'
        ]
        read_only_fields = ['id', 'short_hash', 'created_at']
    
    def get_parent_hashes(self, obj):
        return [parent.short_hash for parent in obj.parent_commits.all()]


class ProjectTagSerializer(serializers.ModelSerializer):
    """Serializer for ProjectTag model"""
    
    commit_hash = serializers.CharField(source='commit.short_hash', read_only=True)
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = ProjectTag
        fields = [
            'id', 'name', 'tag_type', 'release_notes', 'is_prerelease',
            'commit', 'commit_hash', 'created_by', 'created_by_username',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class ProjectPullRequestSerializer(serializers.ModelSerializer):
    """Serializer for ProjectPullRequest model"""
    
    author_username = serializers.CharField(source='author.username', read_only=True)
    source_branch_name = serializers.CharField(source='source_branch.name', read_only=True)
    target_branch_name = serializers.CharField(source='target_branch.name', read_only=True)
    assignee_usernames = serializers.SerializerMethodField()
    reviewer_usernames = serializers.SerializerMethodField()
    merge_commit_hash = serializers.CharField(source='merge_commit.short_hash', read_only=True)
    
    class Meta:
        model = ProjectPullRequest
        fields = [
            'id', 'title', 'description', 'status', 'author', 'author_username',
            'source_branch', 'source_branch_name', 'target_branch', 'target_branch_name',
            'assignees', 'assignee_usernames', 'reviewers', 'reviewer_usernames',
            'merge_commit', 'merge_commit_hash', 'merged_by', 'merged_at',
            'is_mergeable', 'has_conflicts', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'is_mergeable', 'has_conflicts', 'created_at', 'updated_at']
    
    def get_assignee_usernames(self, obj):
        return [user.username for user in obj.assignees.all()]
    
    def get_reviewer_usernames(self, obj):
        return [user.username for user in obj.reviewers.all()]


class ProjectFileVersionSerializer(serializers.ModelSerializer):
    """Serializer for ProjectFileVersion model"""
    
    file_path = serializers.CharField(source='file.path', read_only=True)
    commit_hash = serializers.CharField(source='commit.short_hash', read_only=True)
    
    class Meta:
        model = ProjectFileVersion
        fields = [
            'id', 'file', 'file_path', 'commit', 'commit_hash',
            'content', 'content_hash', 'size', 'change_type',
            'lines_added', 'lines_deleted', 'created_at'
        ]
        read_only_fields = ['id', 'content_hash', 'size', 'created_at']


class CommitCreateSerializer(serializers.Serializer):
    """Serializer for creating commits"""
    
    message = serializers.CharField(max_length=500)
    description = serializers.CharField(required=False, allow_blank=True)
    branch = serializers.UUIDField()
    file_changes = serializers.DictField()
    
    def validate_message(self, value):
        if not value.strip():
            raise serializers.ValidationError("Commit message cannot be empty")
        return value.strip()


class BranchCreateSerializer(serializers.Serializer):
    """Serializer for creating branches"""
    
    name = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    source_branch = serializers.UUIDField(required=False)
    
    def validate_name(self, value):
        # Basic branch name validation
        if not value.strip():
            raise serializers.ValidationError("Branch name cannot be empty")
        if ' ' in value:
            raise serializers.ValidationError("Branch name cannot contain spaces")
        if value.startswith('-') or value.endswith('-'):
            raise serializers.ValidationError("Branch name cannot start or end with dash")
        return value.strip()


class FileDiffSerializer(serializers.Serializer):
    """Serializer for file differences between commits"""
    
    file_path = serializers.CharField()
    change_type = serializers.CharField()
    old_content = serializers.CharField(allow_blank=True)
    new_content = serializers.CharField(allow_blank=True)
    lines_added = serializers.IntegerField()
    lines_deleted = serializers.IntegerField() 