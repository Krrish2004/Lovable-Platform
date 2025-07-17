# Real-time Collaboration & WebSocket Implementation

## 🔄 Real-time Architecture Overview

### Django Channels Configuration

#### ASGI Configuration
```python
# config/asgi.py
import os
import django
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')
django.setup()

from apps.collaboration import routing

application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": AuthMiddlewareStack(
        URLRouter(
            routing.websocket_urlpatterns
        )
    ),
})
```

#### WebSocket Routing
```python
# apps/collaboration/routing.py
from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'ws/project/(?P<project_id>[0-9a-f-]+)/$', consumers.ProjectConsumer.as_asgi()),
    re_path(r'ws/chat/(?P<conversation_id>[0-9a-f-]+)/$', consumers.ChatConsumer.as_asgi()),
    re_path(r'ws/code/(?P<project_id>[0-9a-f-]+)/$', consumers.CodeEditorConsumer.as_asgi()),
]
```

### 📡 WebSocket Consumer Implementation

#### Project Collaboration Consumer
```python
# apps/collaboration/consumers.py
import json
import asyncio
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from apps.projects.models import Project, ProjectFile
from .models import UserPresence, CollaborationSession
from .services import ConflictResolver, OperationalTransform

User = get_user_model()

class ProjectConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer for project collaboration"""
    
    async def connect(self):
        self.project_id = self.scope['url_route']['kwargs']['project_id']
        self.room_group_name = f'project_{self.project_id}'
        self.user = self.scope['user']
        
        # Verify user has access to project
        if not await self.has_project_access():
            await self.close()
            return
        
        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Register user presence
        await self.register_user_presence()
        
        # Notify others of user joining
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_joined',
                'user_id': str(self.user.id),
                'username': self.user.username,
                'avatar': self.user.avatar.url if self.user.avatar else None
            }
        )
    
    async def disconnect(self, close_code):
        # Remove user presence
        await self.remove_user_presence()
        
        # Notify others of user leaving
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_left',
                'user_id': str(self.user.id)
            }
        )
        
        # Leave room group
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )
    
    async def receive(self, text_data):
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(text_data)
            message_type = data.get('type')
            
            if message_type == 'file_edit':
                await self.handle_file_edit(data)
            elif message_type == 'cursor_position':
                await self.handle_cursor_position(data)
            elif message_type == 'file_selection':
                await self.handle_file_selection(data)
            elif message_type == 'user_typing':
                await self.handle_user_typing(data)
            
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Invalid JSON'
            }))
    
    async def handle_file_edit(self, data):
        """Handle real-time file editing with operational transform"""
        file_id = data.get('file_id')
        operation = data.get('operation')  # insert, delete, retain
        position = data.get('position')
        content = data.get('content', '')
        
        # Apply operational transform to resolve conflicts
        transformed_op = await self.apply_operational_transform(
            file_id, operation, position, content
        )
        
        if transformed_op:
            # Broadcast to other users
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'file_changed',
                    'file_id': file_id,
                    'operation': transformed_op,
                    'user_id': str(self.user.id),
                    'timestamp': data.get('timestamp')
                }
            )
    
    async def handle_cursor_position(self, data):
        """Handle cursor position updates"""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'cursor_update',
                'user_id': str(self.user.id),
                'file_id': data.get('file_id'),
                'line': data.get('line'),
                'column': data.get('column')
            }
        )
    
    # WebSocket message handlers
    async def user_joined(self, event):
        await self.send(text_data=json.dumps(event))
    
    async def user_left(self, event):
        await self.send(text_data=json.dumps(event))
    
    async def file_changed(self, event):
        # Don't send back to the user who made the change
        if event['user_id'] != str(self.user.id):
            await self.send(text_data=json.dumps(event))
    
    async def cursor_update(self, event):
        if event['user_id'] != str(self.user.id):
            await self.send(text_data=json.dumps(event))
    
    @database_sync_to_async
    def has_project_access(self):
        """Check if user has access to the project"""
        try:
            project = Project.objects.get(id=self.project_id)
            return (project.user == self.user or 
                   project.collaborators.filter(user=self.user).exists())
        except Project.DoesNotExist:
            return False
    
    @database_sync_to_async
    def register_user_presence(self):
        """Register user as active in the project"""
        UserPresence.objects.update_or_create(
            user=self.user,
            project_id=self.project_id,
            defaults={
                'is_active': True,
                'last_seen': timezone.now()
            }
        )
    
    @database_sync_to_async
    def remove_user_presence(self):
        """Remove user presence"""
        UserPresence.objects.filter(
            user=self.user,
            project_id=self.project_id
        ).update(is_active=False)
    
    @database_sync_to_async
    def apply_operational_transform(self, file_id, operation, position, content):
        """Apply operational transform for conflict resolution"""
        return OperationalTransform.apply_operation(
            file_id, operation, position, content, self.user
        )

class CodeEditorConsumer(AsyncWebsocketConsumer):
    """Specialized consumer for code editor real-time features"""
    
    async def connect(self):
        self.project_id = self.scope['url_route']['kwargs']['project_id']
        self.room_group_name = f'code_editor_{self.project_id}'
        self.user = self.scope['user']
        
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()
    
    async def receive(self, text_data):
        data = json.loads(text_data)
        message_type = data.get('type')
        
        if message_type == 'code_completion_request':
            await self.handle_code_completion(data)
        elif message_type == 'syntax_check':
            await self.handle_syntax_check(data)
        elif message_type == 'auto_save':
            await self.handle_auto_save(data)
    
    async def handle_code_completion(self, data):
        """Handle AI-powered code completion requests"""
        # Queue background task for AI completion
        from apps.ai_engine.tasks import get_code_completion
        
        task = get_code_completion.delay(
            data.get('file_content'),
            data.get('cursor_position'),
            data.get('language')
        )
        
        await self.send(text_data=json.dumps({
            'type': 'completion_pending',
            'task_id': task.id
        }))
```

### 🧩 Operational Transform Implementation

```python
# apps/collaboration/services.py
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from apps.projects.models import ProjectFile
from .models import EditOperation

@dataclass
class Operation:
    """Represents a text editing operation"""
    type: str  # 'insert', 'delete', 'retain'
    position: int
    content: str = ''
    length: int = 0

class OperationalTransform:
    """Implements operational transformation for conflict resolution"""
    
    @staticmethod
    def apply_operation(file_id: str, operation: Dict, position: int, 
                       content: str, user) -> Optional[Dict]:
        """Apply operation with conflict resolution"""
        try:
            file_obj = ProjectFile.objects.get(id=file_id)
            
            # Get pending operations for this file
            pending_ops = EditOperation.objects.filter(
                file=file_obj,
                applied=False
            ).order_by('created_at')
            
            # Transform operation against pending operations
            transformed_op = OperationalTransform._transform_operation(
                Operation(operation['type'], position, content),
                [OperationalTransform._parse_operation(op) for op in pending_ops]
            )
            
            # Record the operation
            EditOperation.objects.create(
                file=file_obj,
                user=user,
                operation_type=transformed_op.type,
                position=transformed_op.position,
                content=transformed_op.content,
                applied=False
            )
            
            # Apply to file content
            new_content = OperationalTransform._apply_to_content(
                file_obj.content, transformed_op
            )
            
            file_obj.content = new_content
            file_obj.save()
            
            # Mark operation as applied
            EditOperation.objects.filter(
                file=file_obj,
                applied=False
            ).update(applied=True)
            
            return {
                'type': transformed_op.type,
                'position': transformed_op.position,
                'content': transformed_op.content
            }
            
        except Exception as e:
            print(f"Error applying operation: {e}")
            return None
    
    @staticmethod
    def _transform_operation(op: Operation, pending_ops: List[Operation]) -> Operation:
        """Transform operation against pending operations"""
        for pending_op in pending_ops:
            op = OperationalTransform._transform_pair(op, pending_op)
        return op
    
    @staticmethod
    def _transform_pair(op1: Operation, op2: Operation) -> Operation:
        """Transform two operations"""
        if op1.position <= op2.position:
            if op1.type == 'insert':
                return Operation(op1.type, op1.position, op1.content)
            elif op1.type == 'delete':
                if op1.position + op1.length <= op2.position:
                    return op1
                else:
                    # Adjust for overlapping delete
                    return Operation(op1.type, op1.position, op1.content, 
                                   min(op1.length, op2.position - op1.position))
        else:
            if op2.type == 'insert':
                return Operation(op1.type, op1.position + len(op2.content), op1.content)
            elif op2.type == 'delete':
                return Operation(op1.type, max(op1.position - op2.length, op2.position), op1.content)
        
        return op1
    
    @staticmethod
    def _apply_to_content(content: str, operation: Operation) -> str:
        """Apply operation to text content"""
        if operation.type == 'insert':
            return content[:operation.position] + operation.content + content[operation.position:]
        elif operation.type == 'delete':
            end_pos = operation.position + operation.length
            return content[:operation.position] + content[end_pos:]
        return content
```

### 🗃️ Collaboration Models

```python
# apps/collaboration/models.py
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid

User = get_user_model()

class UserPresence(models.Model):
    """Track user presence in projects"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE)
    is_active = models.BooleanField(default=True)
    current_file = models.ForeignKey('projects.ProjectFile', on_delete=models.SET_NULL, null=True, blank=True)
    cursor_position = models.JSONField(default=dict)  # {line: 1, column: 10}
    last_seen = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'user_presence'
        unique_together = ['user', 'project']

class CollaborationSession(models.Model):
    """Track collaboration sessions"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE)
    participants = models.ManyToManyField(User, through='SessionParticipant')
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    
class SessionParticipant(models.Model):
    """Track individual participation in collaboration sessions"""
    session = models.ForeignKey(CollaborationSession, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)
    
class EditOperation(models.Model):
    """Track edit operations for operational transform"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    file = models.ForeignKey('projects.ProjectFile', on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    operation_type = models.CharField(max_length=20)  # insert, delete, retain
    position = models.IntegerField()
    content = models.TextField(blank=True)
    applied = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'edit_operations'
        ordering = ['created_at']

class Comment(models.Model):
    """Code comments and discussions"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE)
    file = models.ForeignKey('projects.ProjectFile', on_delete=models.CASCADE, null=True, blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    
    content = models.TextField()
    line_number = models.IntegerField(null=True, blank=True)
    is_resolved = models.BooleanField(default=False)
    
    # Thread support
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'comments'
        ordering = ['created_at']
```

### 🔄 Real-time Event Handlers

```python
# apps/collaboration/signals.py
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from apps.projects.models import ProjectFile
from .models import Comment

channel_layer = get_channel_layer()

@receiver(post_save, sender=ProjectFile)
def file_updated_handler(sender, instance, created, **kwargs):
    """Handle file updates and broadcast to collaborators"""
    room_group_name = f'project_{instance.project.id}'
    
    event_data = {
        'type': 'file_updated' if not created else 'file_created',
        'file_id': str(instance.id),
        'file_path': instance.path,
        'updated_at': instance.updated_at.isoformat()
    }
    
    async_to_sync(channel_layer.group_send)(room_group_name, event_data)

@receiver(post_save, sender=Comment)
def comment_added_handler(sender, instance, created, **kwargs):
    """Handle new comments"""
    if created:
        room_group_name = f'project_{instance.project.id}'
        
        event_data = {
            'type': 'comment_added',
            'comment_id': str(instance.id),
            'file_id': str(instance.file.id) if instance.file else None,
            'user': instance.user.username,
            'content': instance.content,
            'line_number': instance.line_number,
            'created_at': instance.created_at.isoformat()
        }
        
        async_to_sync(channel_layer.group_send)(room_group_name, event_data)
```

### ⚡ Performance Optimizations

```python
# apps/collaboration/middleware.py
from channels.middleware import BaseMiddleware
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.tokens import UntypedToken
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from django.contrib.auth import get_user_model

User = get_user_model()

class JWTAuthMiddleware(BaseMiddleware):
    """JWT authentication for WebSocket connections"""
    
    def __init__(self, inner):
        self.inner = inner
    
    async def __call__(self, scope, receive, send):
        # Get token from query string
        token = self.get_token_from_scope(scope)
        
        if token:
            try:
                # Validate token
                UntypedToken(token)
                user = await self.get_user_from_token(token)
                scope['user'] = user
            except (InvalidToken, TokenError):
                scope['user'] = AnonymousUser()
        else:
            scope['user'] = AnonymousUser()
        
        return await self.inner(scope, receive, send)
    
    def get_token_from_scope(self, scope):
        """Extract JWT token from WebSocket connection"""
        query_string = scope.get('query_string', b'').decode()
        for param in query_string.split('&'):
            if param.startswith('token='):
                return param.split('=')[1]
        return None
    
    @database_sync_to_async
    def get_user_from_token(self, token):
        """Get user from JWT token"""
        from rest_framework_simplejwt.tokens import AccessToken
        access_token = AccessToken(token)
        user_id = access_token['user_id']
        return User.objects.get(id=user_id)
```

This chunk covers real-time collaboration with WebSockets, operational transforms, and presence tracking. The next chunk will cover deployment and DevOps configuration. 