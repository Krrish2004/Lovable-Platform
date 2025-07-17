"""
Views for collaboration app.
"""

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Q, Prefetch
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from .models import (
    CollaborationSession, SessionParticipant, DocumentLock,
    LiveCursor, CollaborationEvent, ChatMessage, SharedComment
)
from .serializers import (
    CollaborationSessionSerializer, SessionParticipantSerializer,
    DocumentLockSerializer, LiveCursorSerializer, CollaborationEventSerializer,
    ChatMessageSerializer, SharedCommentSerializer, SessionCreateSerializer,
    SessionJoinSerializer
)
from apps.projects.models import Project, ProjectFile
from apps.projects.permissions import IsProjectOwnerOrCollaborator


class CollaborationSessionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing collaboration sessions.
    """
    serializer_class = CollaborationSessionSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['is_active', 'project', 'allow_anonymous']
    search_fields = ['session_id', 'project__name']
    ordering_fields = ['created_at', 'ended_at', 'participant_count']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Filter sessions based on user access."""
        user = self.request.user
        
        # Show sessions for projects the user owns or collaborates on
        return CollaborationSession.objects.select_related(
            'project', 'host'
        ).prefetch_related(
            'participants__user'
        ).filter(
            Q(project__owner=user) |
            Q(project__collaborators__user=user) |
            Q(host=user) |
            Q(participants__user=user)
        ).distinct()
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'create':
            return SessionCreateSerializer
        elif self.action == 'join':
            return SessionJoinSerializer
        return super().get_serializer_class()
    
    def perform_create(self, serializer):
        """Create session with current user as host."""
        serializer.save()
    
    @action(detail=True, methods=['post'])
    def join(self, request, pk=None):
        """Join a collaboration session."""
        session = self.get_object()
        serializer = SessionJoinSerializer(data=request.data, context={'request': request})
        
        if serializer.is_valid():
            # Create or reactivate participant
            participant, created = SessionParticipant.objects.get_or_create(
                session=session,
                user=request.user,
                defaults={
                    'display_name': serializer.validated_data.get(
                        'display_name',
                        request.user.get_full_name() or request.user.username
                    ),
                    'cursor_color': f'#{hash(request.user.username) % 16777215:06x}',
                }
            )
            
            if not created:
                participant.is_active = True
                participant.save(update_fields=['is_active'])
            
            return Response({
                'message': 'Successfully joined session',
                'participant': SessionParticipantSerializer(participant).data,
                'session': CollaborationSessionSerializer(session).data,
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def leave(self, request, pk=None):
        """Leave a collaboration session."""
        session = self.get_object()
        
        try:
            participant = session.participants.get(user=request.user, is_active=True)
            participant.leave_session()
            
            return Response({'message': 'Successfully left session'})
        except SessionParticipant.DoesNotExist:
            return Response(
                {'error': 'Not a participant in this session'},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def end(self, request, pk=None):
        """End a collaboration session (host only)."""
        session = self.get_object()
        
        if session.host != request.user:
            return Response(
                {'error': 'Only the host can end the session'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        session.end_session()
        return Response({'message': 'Session ended successfully'})
    
    @action(detail=True, methods=['get'])
    def participants(self, request, pk=None):
        """Get session participants."""
        session = self.get_object()
        participants = session.participants.filter(is_active=True).select_related('user')
        serializer = SessionParticipantSerializer(participants, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def events(self, request, pk=None):
        """Get session events."""
        session = self.get_object()
        events = session.events.select_related('user', 'file').order_by('-created_at')[:50]
        serializer = CollaborationEventSerializer(events, many=True)
        return Response(serializer.data)


class SessionParticipantViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for session participants (read-only).
    """
    serializer_class = SessionParticipantSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['is_active', 'session']
    ordering_fields = ['joined_at', 'left_at']
    ordering = ['joined_at']
    
    def get_queryset(self):
        """Filter participants based on session access."""
        user = self.request.user
        
        return SessionParticipant.objects.select_related(
            'user', 'session'
        ).filter(
            Q(session__project__owner=user) |
            Q(session__project__collaborators__user=user) |
            Q(session__host=user) |
            Q(user=user)
        ).distinct()


class DocumentLockViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing document locks.
    """
    serializer_class = DocumentLockSerializer
    permission_classes = [permissions.IsAuthenticated, IsProjectOwnerOrCollaborator]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['is_active', 'lock_type', 'file', 'session']
    ordering_fields = ['created_at', 'expires_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Filter locks based on session access."""
        user = self.request.user
        
        return DocumentLock.objects.select_related(
            'file', 'user', 'session'
        ).filter(
            Q(session__project__owner=user) |
            Q(session__project__collaborators__user=user) |
            Q(session__host=user) |
            Q(session__participants__user=user)
        ).distinct()
    
    def perform_create(self, serializer):
        """Create lock with current user."""
        # Get session from context or request data
        session_id = self.request.data.get('session_id')
        session = get_object_or_404(CollaborationSession, session_id=session_id)
        
        serializer.save(user=self.request.user, session=session)
    
    @action(detail=True, methods=['post'])
    def release(self, request, pk=None):
        """Release a document lock."""
        lock = self.get_object()
        
        if lock.user != request.user:
            return Response(
                {'error': 'Can only release your own locks'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        lock.release_lock()
        return Response({'message': 'Lock released successfully'})


class LiveCursorViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing live cursor positions.
    """
    serializer_class = LiveCursorSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['is_active', 'file', 'participant__session']
    ordering_fields = ['last_activity']
    ordering = ['-last_activity']
    
    def get_queryset(self):
        """Filter cursors based on session access."""
        user = self.request.user
        
        return LiveCursor.objects.select_related(
            'participant__user', 'participant__session', 'file'
        ).filter(
            Q(participant__session__project__owner=user) |
            Q(participant__session__project__collaborators__user=user) |
            Q(participant__session__host=user) |
            Q(participant__user=user)
        ).distinct()


class CollaborationEventViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for collaboration events (read-only).
    """
    serializer_class = CollaborationEventSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['event_type', 'session', 'user']
    search_fields = ['event_type', 'data']
    ordering_fields = ['created_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Filter events based on session access."""
        user = self.request.user
        
        return CollaborationEvent.objects.select_related(
            'user', 'session', 'file'
        ).filter(
            Q(session__project__owner=user) |
            Q(session__project__collaborators__user=user) |
            Q(session__host=user) |
            Q(session__participants__user=user)
        ).distinct()


class ChatMessageViewSet(viewsets.ModelViewSet):
    """
    ViewSet for chat messages.
    """
    serializer_class = ChatMessageSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['message_type', 'session']
    search_fields = ['content']
    ordering_fields = ['created_at']
    ordering = ['created_at']
    
    def get_queryset(self):
        """Filter messages based on session access."""
        user = self.request.user
        
        return ChatMessage.objects.select_related(
            'user', 'session', 'file'
        ).filter(
            Q(session__project__owner=user) |
            Q(session__project__collaborators__user=user) |
            Q(session__host=user) |
            Q(session__participants__user=user)
        ).distinct()
    
    def get_serializer_context(self):
        """Add session to serializer context."""
        context = super().get_serializer_context()
        
        if self.request.method == 'POST':
            session_id = self.request.data.get('session_id')
            if session_id:
                context['session'] = get_object_or_404(
                    CollaborationSession, 
                    session_id=session_id
                )
        
        return context
    
    @action(detail=True, methods=['post'])
    def edit(self, request, pk=None):
        """Edit a chat message."""
        message = self.get_object()
        
        if message.user != request.user:
            return Response(
                {'error': 'Can only edit your own messages'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        content = request.data.get('content', '').strip()
        if not content:
            return Response(
                {'error': 'Content is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        message.content = content
        message.is_edited = True
        message.edited_at = timezone.now()
        message.save(update_fields=['content', 'is_edited', 'edited_at'])
        
        serializer = self.get_serializer(message)
        return Response(serializer.data)


class SharedCommentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for shared comments.
    """
    serializer_class = SharedCommentSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['comment_type', 'is_resolved', 'file', 'session']
    search_fields = ['content']
    ordering_fields = ['created_at', 'line_start']
    ordering = ['line_start', 'created_at']
    
    def get_queryset(self):
        """Filter comments based on session access."""
        user = self.request.user
        
        return SharedComment.objects.select_related(
            'author', 'resolved_by', 'file', 'session'
        ).filter(
            Q(session__project__owner=user) |
            Q(session__project__collaborators__user=user) |
            Q(session__host=user) |
            Q(session__participants__user=user)
        ).distinct()
    
    def get_serializer_context(self):
        """Add session to serializer context."""
        context = super().get_serializer_context()
        
        if self.request.method == 'POST':
            session_id = self.request.data.get('session_id')
            if session_id:
                context['session'] = get_object_or_404(
                    CollaborationSession, 
                    session_id=session_id
                )
        
        return context
    
    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        """Resolve a comment."""
        comment = self.get_object()
        
        # Check if user can resolve (author or project collaborator)
        if (comment.author != request.user and 
            comment.session.project.owner != request.user and
            not comment.session.project.collaborators.filter(user=request.user).exists()):
            return Response(
                {'error': 'Cannot resolve this comment'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        comment.resolve(request.user)
        serializer = self.get_serializer(comment)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def unresolve(self, request, pk=None):
        """Unresolve a comment."""
        comment = self.get_object()
        
        # Check if user can unresolve
        if (comment.resolved_by != request.user and 
            comment.session.project.owner != request.user):
            return Response(
                {'error': 'Cannot unresolve this comment'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        comment.is_resolved = False
        comment.resolved_by = None
        comment.resolved_at = None
        comment.save(update_fields=['is_resolved', 'resolved_by', 'resolved_at'])
        
        serializer = self.get_serializer(comment)
        return Response(serializer.data)


class UserPresenceView(APIView):
    """
    View for managing user presence/online status.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Get current user's presence and other online users"""
        user = request.user
        
        # Get active participants from current sessions
        active_participants = SessionParticipant.objects.filter(
            is_active=True
        ).select_related('user', 'session').order_by('-updated_at')
        
        # Get unique online users
        online_users = []
        seen_users = set()
        
        for participant in active_participants:
            if participant.user.id not in seen_users:
                online_users.append({
                    'id': participant.user.id,
                    'username': participant.user.username,
                    'email': participant.user.email,
                    'current_session': participant.session.session_id if participant.session else None,
                    'current_project': participant.session.project.name if participant.session and participant.session.project else None,
                    'last_seen': participant.left_at or participant.updated_at,
                    'status': 'active' if participant.is_active else 'away'
                })
                seen_users.add(participant.user.id)
        
        # Get current user's presence
        current_user_participant = SessionParticipant.objects.filter(
            user=user, is_active=True
        ).first()
        
        current_presence = {
            'status': 'active' if current_user_participant else 'offline',
            'current_session': current_user_participant.session.session_id if current_user_participant else None,
            'current_project': current_user_participant.session.project.name if current_user_participant and current_user_participant.session.project else None,
            'last_seen': current_user_participant.last_seen if current_user_participant else timezone.now()
        }
        
        return Response({
            'current_user': current_presence,
            'online_users': online_users[:50],  # Limit to 50 users
            'total_online': len(online_users)
        })
    
    def patch(self, request):
        """Update user presence status"""
        status_value = request.data.get('status', 'active')
        current_project = request.data.get('current_project')
        
        # Update user's active sessions
        active_participants = SessionParticipant.objects.filter(
            user=request.user, is_active=True
        )
        
        if status_value == 'offline':
            # Set all sessions to inactive
            active_participants.update(
                is_active=False,
                left_at=timezone.now()
            )
        else:
            # Update last seen time
            active_participants.update(
                last_seen=timezone.now()
            )
        
        return Response({
            'status': status_value,
            'updated_at': timezone.now()
        }) 