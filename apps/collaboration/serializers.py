"""
Serializers for collaboration app.
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    CollaborationSession, SessionParticipant, DocumentLock,
    LiveCursor, CollaborationEvent, ChatMessage, SharedComment
)
from apps.projects.serializers import ProjectDetailSerializer, ProjectFileSerializer
from apps.users.serializers import UserSerializer

User = get_user_model()


class CollaborationSessionSerializer(serializers.ModelSerializer):
    """Serializer for collaboration sessions."""
    
    project = ProjectDetailSerializer(read_only=True)
    host = UserSerializer(read_only=True)
    participant_count = serializers.ReadOnlyField()
    participants = serializers.SerializerMethodField()
    
    class Meta:
        model = CollaborationSession
        fields = [
            'id', 'session_id', 'project', 'host', 'is_active',
            'max_participants', 'allow_anonymous', 'settings',
            'participant_count', 'participants', 'created_at', 'ended_at'
        ]
        read_only_fields = ['session_id', 'host']
    
    def get_participants(self, obj):
        """Get active participants."""
        active_participants = obj.participants.filter(is_active=True).select_related('user')
        return SessionParticipantSerializer(active_participants, many=True).data


class SessionParticipantSerializer(serializers.ModelSerializer):
    """Serializer for session participants."""
    
    user = UserSerializer(read_only=True)
    session_id = serializers.CharField(source='session.session_id', read_only=True)
    
    class Meta:
        model = SessionParticipant
        fields = [
            'id', 'session_id', 'user', 'joined_at', 'left_at',
            'is_active', 'cursor_color', 'display_name'
        ]
        read_only_fields = ['user', 'joined_at', 'left_at']


class DocumentLockSerializer(serializers.ModelSerializer):
    """Serializer for document locks."""
    
    file = ProjectFileSerializer(read_only=True)
    user = UserSerializer(read_only=True)
    session_id = serializers.CharField(source='session.session_id', read_only=True)
    is_expired = serializers.ReadOnlyField()
    
    class Meta:
        model = DocumentLock
        fields = [
            'id', 'file', 'session_id', 'user', 'lock_type',
            'is_active', 'expires_at', 'auto_release_seconds',
            'locked_ranges', 'is_expired', 'created_at'
        ]
        read_only_fields = ['user', 'session_id']


class LiveCursorSerializer(serializers.ModelSerializer):
    """Serializer for live cursor positions."""
    
    participant = SessionParticipantSerializer(read_only=True)
    file = ProjectFileSerializer(read_only=True)
    has_selection = serializers.ReadOnlyField()
    
    class Meta:
        model = LiveCursor
        fields = [
            'id', 'participant', 'file', 'line', 'column',
            'selection_start_line', 'selection_start_column',
            'selection_end_line', 'selection_end_column',
            'has_selection', 'last_activity', 'is_active'
        ]


class CollaborationEventSerializer(serializers.ModelSerializer):
    """Serializer for collaboration events."""
    
    user = UserSerializer(read_only=True)
    file = ProjectFileSerializer(read_only=True)
    session_id = serializers.CharField(source='session.session_id', read_only=True)
    event_type_display = serializers.CharField(source='get_event_type_display', read_only=True)
    
    class Meta:
        model = CollaborationEvent
        fields = [
            'id', 'session_id', 'user', 'event_type', 'event_type_display',
            'file', 'data', 'metadata', 'created_at'
        ]
        read_only_fields = ['user', 'session_id']


class ChatMessageSerializer(serializers.ModelSerializer):
    """Serializer for chat messages."""
    
    user = UserSerializer(read_only=True)
    file = ProjectFileSerializer(read_only=True)
    session_id = serializers.CharField(source='session.session_id', read_only=True)
    message_type_display = serializers.CharField(source='get_message_type_display', read_only=True)
    
    class Meta:
        model = ChatMessage
        fields = [
            'id', 'session_id', 'user', 'message_type', 'message_type_display',
            'content', 'file', 'metadata', 'is_edited', 'edited_at',
            'created_at'
        ]
        read_only_fields = ['user', 'session_id', 'is_edited', 'edited_at']
    
    def create(self, validated_data):
        """Create chat message with current user."""
        validated_data['user'] = self.context['request'].user
        validated_data['session'] = self.context['session']
        return super().create(validated_data)


class SharedCommentSerializer(serializers.ModelSerializer):
    """Serializer for shared comments."""
    
    author = UserSerializer(read_only=True)
    resolved_by = UserSerializer(read_only=True)
    file = ProjectFileSerializer(read_only=True)
    session_id = serializers.CharField(source='session.session_id', read_only=True)
    comment_type_display = serializers.CharField(source='get_comment_type_display', read_only=True)
    replies = serializers.SerializerMethodField()
    
    class Meta:
        model = SharedComment
        fields = [
            'id', 'session_id', 'file', 'author', 'line_start', 'line_end',
            'column_start', 'column_end', 'comment_type', 'comment_type_display',
            'content', 'is_resolved', 'resolved_by', 'resolved_at',
            'parent_comment', 'replies', 'created_at'
        ]
        read_only_fields = ['author', 'resolved_by', 'resolved_at']
    
    def get_replies(self, obj):
        """Get comment replies."""
        if obj.parent_comment is None:
            replies = obj.replies.all().order_by('created_at')
            return SharedCommentSerializer(replies, many=True, context=self.context).data
        return []
    
    def create(self, validated_data):
        """Create comment with current user."""
        validated_data['author'] = self.context['request'].user
        validated_data['session'] = self.context['session']
        return super().create(validated_data)


class SessionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating collaboration sessions."""
    
    project_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = CollaborationSession
        fields = [
            'project_id', 'max_participants', 'allow_anonymous', 'settings'
        ]
    
    def create(self, validated_data):
        """Create session with unique session ID."""
        import uuid
        from apps.projects.models import Project
        
        project_id = validated_data.pop('project_id')
        project = Project.objects.get(id=project_id)
        
        validated_data['project'] = project
        validated_data['host'] = self.context['request'].user
        validated_data['session_id'] = str(uuid.uuid4())
        
        return super().create(validated_data)


class SessionJoinSerializer(serializers.Serializer):
    """Serializer for joining a session."""
    
    session_id = serializers.CharField()
    display_name = serializers.CharField(max_length=100, required=False)
    
    def validate_session_id(self, value):
        """Validate session exists and is active."""
        try:
            session = CollaborationSession.objects.get(
                session_id=value,
                is_active=True
            )
            self.session = session
            return value
        except CollaborationSession.DoesNotExist:
            raise serializers.ValidationError("Session not found or inactive")
    
    def validate(self, data):
        """Additional validation."""
        session = self.session
        user = self.context['request'].user
        
        # Check if session is at capacity
        if session.participant_count >= session.max_participants:
            raise serializers.ValidationError("Session is at capacity")
        
        # Check if user has access to the project
        project = session.project
        if (project.visibility == 'private' and 
            project.owner != user and 
            not project.collaborators.filter(user=user).exists()):
            raise serializers.ValidationError("No access to this project")
        
        return data 