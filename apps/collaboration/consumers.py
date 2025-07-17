"""
WebSocket consumers for real-time collaboration.
"""

import json
import uuid
from datetime import timedelta
from django.utils import timezone
from django.contrib.auth import get_user_model
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import (
    CollaborationSession, SessionParticipant, DocumentLock,
    LiveCursor, CollaborationEvent, ChatMessage
)
from apps.projects.models import Project, ProjectFile

User = get_user_model()


class CollaborationConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for real-time collaboration features.
    """
    
    async def connect(self):
        """Handle WebSocket connection."""
        self.session_id = self.scope['url_route']['kwargs']['session_id']
        self.user = self.scope['user']
        self.group_name = f'collaboration_{self.session_id}'
        
        # Authenticate user
        if not self.user.is_authenticated:
            await self.close()
            return
        
        # Verify session exists and user has access
        try:
            self.session = await self.get_session()
            if not self.session:
                await self.close()
                return
        except Exception:
            await self.close()
            return
        
        # Join session group
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        
        # Add participant to session
        self.participant = await self.add_participant()
        
        # Accept WebSocket connection
        await self.accept()
        
        # Send current session state
        await self.send_session_state()
        
        # Notify others of new participant
        await self.channel_layer.group_send(
            self.group_name,
            {
                'type': 'participant_joined',
                'participant': await self.serialize_participant(self.participant),
            }
        )
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection."""
        if hasattr(self, 'participant'):
            # Remove participant
            await self.remove_participant()
            
            # Notify others of participant leaving
            await self.channel_layer.group_send(
                self.group_name,
                {
                    'type': 'participant_left',
                    'participant_id': self.participant.id,
                    'user_id': self.user.id,
                }
            )
        
        # Leave session group
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)
    
    async def receive(self, text_data):
        """Handle incoming WebSocket messages."""
        try:
            data = json.loads(text_data)
            message_type = data.get('type')
            
            if message_type == 'cursor_update':
                await self.handle_cursor_update(data)
            elif message_type == 'file_edit':
                await self.handle_file_edit(data)
            elif message_type == 'chat_message':
                await self.handle_chat_message(data)
            elif message_type == 'comment_add':
                await self.handle_comment_add(data)
            elif message_type == 'lock_request':
                await self.handle_lock_request(data)
            elif message_type == 'lock_release':
                await self.handle_lock_release(data)
            elif message_type == 'file_open':
                await self.handle_file_open(data)
            elif message_type == 'file_close':
                await self.handle_file_close(data)
            else:
                await self.send_error(f"Unknown message type: {message_type}")
                
        except json.JSONDecodeError:
            await self.send_error("Invalid JSON data")
        except Exception as e:
            await self.send_error(f"Error processing message: {str(e)}")
    
    async def handle_cursor_update(self, data):
        """Handle cursor position updates."""
        file_id = data.get('file_id')
        line = data.get('line', 1)
        column = data.get('column', 1)
        selection = data.get('selection', {})
        
        if not file_id:
            return
        
        # Update cursor position
        await self.update_cursor_position(file_id, line, column, selection)
        
        # Broadcast to other participants
        await self.channel_layer.group_send(
            self.group_name,
            {
                'type': 'cursor_moved',
                'user_id': self.user.id,
                'participant_id': self.participant.id,
                'file_id': file_id,
                'line': line,
                'column': column,
                'selection': selection,
                'cursor_color': self.participant.cursor_color,
            }
        )
    
    async def handle_file_edit(self, data):
        """Handle file content changes."""
        file_id = data.get('file_id')
        changes = data.get('changes', [])
        version = data.get('version', 0)
        
        if not file_id or not changes:
            return
        
        # Check if user has edit lock
        has_lock = await self.check_edit_lock(file_id)
        if not has_lock:
            await self.send_error("No edit lock for this file")
            return
        
        # Apply changes to file
        success = await self.apply_file_changes(file_id, changes, version)
        if not success:
            await self.send_error("Failed to apply changes")
            return
        
        # Broadcast changes to other participants
        await self.channel_layer.group_send(
            self.group_name,
            {
                'type': 'file_changed',
                'user_id': self.user.id,
                'file_id': file_id,
                'changes': changes,
                'version': version + 1,
            }
        )
    
    async def handle_chat_message(self, data):
        """Handle chat messages."""
        content = data.get('content', '').strip()
        message_type = data.get('message_type', 'text')
        file_id = data.get('file_id')
        
        if not content:
            return
        
        # Create chat message
        message = await self.create_chat_message(content, message_type, file_id)
        
        # Broadcast to all participants
        await self.channel_layer.group_send(
            self.group_name,
            {
                'type': 'chat_message_received',
                'message': await self.serialize_chat_message(message),
            }
        )
    
    async def handle_lock_request(self, data):
        """Handle document lock requests."""
        file_id = data.get('file_id')
        lock_type = data.get('lock_type', 'edit')
        
        if not file_id:
            return
        
        # Try to acquire lock
        lock = await self.acquire_lock(file_id, lock_type)
        if lock:
            await self.send(text_data=json.dumps({
                'type': 'lock_acquired',
                'file_id': file_id,
                'lock_type': lock_type,
                'lock_id': lock.id,
            }))
            
            # Notify others
            await self.channel_layer.group_send(
                self.group_name,
                {
                    'type': 'lock_status_changed',
                    'user_id': self.user.id,
                    'file_id': file_id,
                    'lock_type': lock_type,
                    'acquired': True,
                }
            )
        else:
            await self.send_error("Could not acquire lock")
    
    async def handle_lock_release(self, data):
        """Handle lock release requests."""
        file_id = data.get('file_id')
        lock_type = data.get('lock_type', 'edit')
        
        # Release lock
        released = await self.release_lock(file_id, lock_type)
        if released:
            await self.send(text_data=json.dumps({
                'type': 'lock_released',
                'file_id': file_id,
                'lock_type': lock_type,
            }))
            
            # Notify others
            await self.channel_layer.group_send(
                self.group_name,
                {
                    'type': 'lock_status_changed',
                    'user_id': self.user.id,
                    'file_id': file_id,
                    'lock_type': lock_type,
                    'acquired': False,
                }
            )
    
    # WebSocket message handlers for group events
    async def participant_joined(self, event):
        """Send participant joined notification."""
        await self.send(text_data=json.dumps({
            'type': 'participant_joined',
            'participant': event['participant'],
        }))
    
    async def participant_left(self, event):
        """Send participant left notification."""
        await self.send(text_data=json.dumps({
            'type': 'participant_left',
            'participant_id': event['participant_id'],
            'user_id': event['user_id'],
        }))
    
    async def cursor_moved(self, event):
        """Send cursor movement update."""
        # Don't send to the user who moved the cursor
        if event['user_id'] != self.user.id:
            await self.send(text_data=json.dumps({
                'type': 'cursor_moved',
                'user_id': event['user_id'],
                'participant_id': event['participant_id'],
                'file_id': event['file_id'],
                'line': event['line'],
                'column': event['column'],
                'selection': event['selection'],
                'cursor_color': event['cursor_color'],
            }))
    
    async def file_changed(self, event):
        """Send file change notification."""
        # Don't send to the user who made the change
        if event['user_id'] != self.user.id:
            await self.send(text_data=json.dumps({
                'type': 'file_changed',
                'user_id': event['user_id'],
                'file_id': event['file_id'],
                'changes': event['changes'],
                'version': event['version'],
            }))
    
    async def chat_message_received(self, event):
        """Send chat message to participants."""
        await self.send(text_data=json.dumps({
            'type': 'chat_message',
            'message': event['message'],
        }))
    
    async def lock_status_changed(self, event):
        """Send lock status change notification."""
        await self.send(text_data=json.dumps({
            'type': 'lock_status_changed',
            'user_id': event['user_id'],
            'file_id': event['file_id'],
            'lock_type': event['lock_type'],
            'acquired': event['acquired'],
        }))
    
    # Database operations
    @database_sync_to_async
    def get_session(self):
        """Get collaboration session."""
        try:
            session = CollaborationSession.objects.select_related('project').get(
                session_id=self.session_id,
                is_active=True
            )
            
            # Check if user has access to the project
            project = session.project
            if (project.visibility == 'private' and 
                project.owner != self.user and 
                not project.collaborators.filter(user=self.user).exists()):
                return None
            
            return session
        except CollaborationSession.DoesNotExist:
            return None
    
    @database_sync_to_async
    def add_participant(self):
        """Add user as session participant."""
        participant, created = SessionParticipant.objects.get_or_create(
            session=self.session,
            user=self.user,
            defaults={
                'display_name': self.user.get_full_name() or self.user.username,
                'cursor_color': f'#{hash(self.user.username) % 16777215:06x}',
            }
        )
        
        if not created:
            # Reactivate if previously left
            participant.is_active = True
            participant.save(update_fields=['is_active'])
        
        return participant
    
    @database_sync_to_async
    def remove_participant(self):
        """Remove user from session."""
        self.participant.leave_session()
    
    async def send_error(self, message):
        """Send error message to client."""
        await self.send(text_data=json.dumps({
            'type': 'error',
            'message': message,
        }))
    
    async def send_session_state(self):
        """Send current session state to new participant."""
        participants = await self.get_active_participants()
        active_locks = await self.get_active_locks()
        recent_messages = await self.get_recent_chat_messages()
        
        await self.send(text_data=json.dumps({
            'type': 'session_state',
            'session_id': self.session_id,
            'participants': participants,
            'locks': active_locks,
            'recent_messages': recent_messages,
        }))
    
    @database_sync_to_async
    def get_active_participants(self):
        """Get list of active participants."""
        participants = self.session.participants.filter(is_active=True).select_related('user')
        return [
            {
                'id': p.id,
                'user_id': p.user.id,
                'username': p.user.username,
                'display_name': p.display_name,
                'cursor_color': p.cursor_color,
                'joined_at': p.joined_at.isoformat(),
            }
            for p in participants
        ]
    
    @database_sync_to_async
    def serialize_participant(self, participant):
        """Serialize participant for JSON."""
        return {
            'id': participant.id,
            'user_id': participant.user.id,
            'username': participant.user.username,
            'display_name': participant.display_name,
            'cursor_color': participant.cursor_color,
            'joined_at': participant.joined_at.isoformat(),
        }
    
    # Additional database operations would go here...
    # (cursor updates, file operations, chat messages, etc.) 