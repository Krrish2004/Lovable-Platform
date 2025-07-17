"""
Collaboration models for real-time collaborative features.
"""

from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.common.models import TimestampedModel
from apps.projects.models import Project, ProjectFile


class CollaborationSession(TimestampedModel):
    """
    Active collaboration session for a project.
    """
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='collaboration_sessions'
    )
    host = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='hosted_sessions'
    )
    session_id = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)
    max_participants = models.PositiveIntegerField(default=10)
    allow_anonymous = models.BooleanField(default=False)
    ended_at = models.DateTimeField(null=True, blank=True)
    
    # Session settings
    settings = models.JSONField(default=dict, blank=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['session_id']),
            models.Index(fields=['project', 'is_active']),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Session {self.session_id} for {self.project.name}"
    
    def end_session(self):
        """End the collaboration session."""
        self.is_active = False
        self.ended_at = timezone.now()
        self.save(update_fields=['is_active', 'ended_at'])
    
    @property
    def participant_count(self):
        """Get current number of participants."""
        return self.participants.filter(is_active=True).count()


class SessionParticipant(TimestampedModel):
    """
    Participant in a collaboration session.
    """
    session = models.ForeignKey(
        CollaborationSession,
        on_delete=models.CASCADE,
        related_name='participants'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='collaboration_participations'
    )
    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    # Participant metadata
    cursor_color = models.CharField(max_length=7, default='#3B82F6')  # Hex color
    display_name = models.CharField(max_length=100, blank=True)
    
    class Meta:
        unique_together = ['session', 'user']
        indexes = [
            models.Index(fields=['session', 'is_active']),
        ]
        ordering = ['joined_at']
    
    def __str__(self):
        return f"{self.user.username} in {self.session.session_id}"
    
    def leave_session(self):
        """Mark participant as left."""
        self.is_active = False
        self.left_at = timezone.now()
        self.save(update_fields=['is_active', 'left_at'])


class DocumentLock(TimestampedModel):
    """
    Lock on a specific document/file for editing.
    """
    LOCK_TYPES = (
        ('edit', 'Edit Lock'),
        ('read', 'Read Lock'),
    )
    
    file = models.ForeignKey(
        ProjectFile,
        on_delete=models.CASCADE,
        related_name='locks'
    )
    session = models.ForeignKey(
        CollaborationSession,
        on_delete=models.CASCADE,
        related_name='document_locks'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='document_locks'
    )
    lock_type = models.CharField(max_length=10, choices=LOCK_TYPES, default='edit')
    is_active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    auto_release_seconds = models.PositiveIntegerField(default=300)  # 5 minutes
    
    # Lock metadata
    locked_ranges = models.JSONField(default=list, blank=True)  # Line ranges being edited
    
    class Meta:
        unique_together = ['file', 'session', 'user', 'lock_type']
        indexes = [
            models.Index(fields=['file', 'is_active']),
            models.Index(fields=['session', 'is_active']),
            models.Index(fields=['expires_at']),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.lock_type} lock on {self.file.name} by {self.user.username}"
    
    def release_lock(self):
        """Release the document lock."""
        self.is_active = False
        self.save(update_fields=['is_active'])
    
    @property
    def is_expired(self):
        """Check if lock has expired."""
        if self.expires_at:
            return timezone.now() > self.expires_at
        return False


class LiveCursor(TimestampedModel):
    """
    Real-time cursor position tracking.
    """
    participant = models.ForeignKey(
        SessionParticipant,
        on_delete=models.CASCADE,
        related_name='cursors'
    )
    file = models.ForeignKey(
        ProjectFile,
        on_delete=models.CASCADE,
        related_name='live_cursors'
    )
    
    # Cursor position
    line = models.PositiveIntegerField(default=1)
    column = models.PositiveIntegerField(default=1)
    
    # Selection range (if any)
    selection_start_line = models.PositiveIntegerField(null=True, blank=True)
    selection_start_column = models.PositiveIntegerField(null=True, blank=True)
    selection_end_line = models.PositiveIntegerField(null=True, blank=True)
    selection_end_column = models.PositiveIntegerField(null=True, blank=True)
    
    # Metadata
    last_activity = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['participant', 'file']
        indexes = [
            models.Index(fields=['file', 'is_active']),
            models.Index(fields=['last_activity']),
        ]
        ordering = ['-last_activity']
    
    def __str__(self):
        return f"Cursor for {self.participant.user.username} in {self.file.name}"
    
    @property
    def has_selection(self):
        """Check if cursor has a text selection."""
        return all([
            self.selection_start_line is not None,
            self.selection_start_column is not None,
            self.selection_end_line is not None,
            self.selection_end_column is not None,
        ])


class CollaborationEvent(TimestampedModel):
    """
    Event log for collaboration activities.
    """
    EVENT_TYPES = (
        ('join', 'User Joined'),
        ('leave', 'User Left'),
        ('edit_start', 'Started Editing'),
        ('edit_end', 'Stopped Editing'),
        ('file_open', 'Opened File'),
        ('file_close', 'Closed File'),
        ('lock_acquire', 'Acquired Lock'),
        ('lock_release', 'Released Lock'),
        ('cursor_move', 'Cursor Moved'),
        ('selection_change', 'Selection Changed'),
        ('comment', 'Added Comment'),
        ('chat_message', 'Chat Message'),
    )
    
    session = models.ForeignKey(
        CollaborationSession,
        on_delete=models.CASCADE,
        related_name='events'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='collaboration_events'
    )
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES)
    
    # Optional file reference
    file = models.ForeignKey(
        ProjectFile,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='collaboration_events'
    )
    
    # Event data
    data = models.JSONField(default=dict, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['session', 'created_at']),
            models.Index(fields=['event_type', 'created_at']),
            models.Index(fields=['user', 'created_at']),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.get_event_type_display()}"


class ChatMessage(TimestampedModel):
    """
    Chat messages within a collaboration session.
    """
    MESSAGE_TYPES = (
        ('text', 'Text Message'),
        ('system', 'System Message'),
        ('code', 'Code Snippet'),
        ('file_share', 'File Share'),
    )
    
    session = models.ForeignKey(
        CollaborationSession,
        on_delete=models.CASCADE,
        related_name='chat_messages'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='chat_messages',
        null=True,
        blank=True  # For system messages
    )
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPES, default='text')
    content = models.TextField()
    
    # Optional file reference
    file = models.ForeignKey(
        ProjectFile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='chat_mentions'
    )
    
    # Message metadata
    metadata = models.JSONField(default=dict, blank=True)
    is_edited = models.BooleanField(default=False)
    edited_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['session', 'created_at']),
            models.Index(fields=['message_type']),
        ]
        ordering = ['created_at']
    
    def __str__(self):
        sender = self.user.username if self.user else 'System'
        return f"{sender}: {self.content[:50]}..."


class SharedComment(TimestampedModel):
    """
    Comments on specific lines/sections of code.
    """
    COMMENT_TYPES = (
        ('general', 'General Comment'),
        ('suggestion', 'Suggestion'),
        ('issue', 'Issue'),
        ('question', 'Question'),
        ('resolved', 'Resolved'),
    )
    
    session = models.ForeignKey(
        CollaborationSession,
        on_delete=models.CASCADE,
        related_name='comments'
    )
    file = models.ForeignKey(
        ProjectFile,
        on_delete=models.CASCADE,
        related_name='shared_comments'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='shared_comments'
    )
    
    # Comment position
    line_start = models.PositiveIntegerField()
    line_end = models.PositiveIntegerField()
    column_start = models.PositiveIntegerField(default=0)
    column_end = models.PositiveIntegerField(default=0)
    
    # Comment data
    comment_type = models.CharField(max_length=20, choices=COMMENT_TYPES, default='general')
    content = models.TextField()
    is_resolved = models.BooleanField(default=False)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_comments'
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    # Thread support
    parent_comment = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies'
    )
    
    class Meta:
        indexes = [
            models.Index(fields=['file', 'line_start']),
            models.Index(fields=['session', 'created_at']),
            models.Index(fields=['is_resolved']),
        ]
        ordering = ['line_start', 'created_at']
    
    def __str__(self):
        return f"Comment by {self.author.username} on {self.file.name}:{self.line_start}"
    
    def resolve(self, resolved_by_user):
        """Mark comment as resolved."""
        self.is_resolved = True
        self.resolved_by = resolved_by_user
        self.resolved_at = timezone.now()
        self.save(update_fields=['is_resolved', 'resolved_by', 'resolved_at']) 