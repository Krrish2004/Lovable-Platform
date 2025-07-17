"""
Management command to create test data for collaboration app.
"""

import uuid
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from apps.projects.models import Project, ProjectFile
from apps.collaboration.models import (
    CollaborationSession, SessionParticipant, DocumentLock,
    LiveCursor, CollaborationEvent, ChatMessage, SharedComment
)

User = get_user_model()


class Command(BaseCommand):
    help = 'Create test data for collaboration app'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--clean',
            action='store_true',
            help='Clean existing collaboration data first',
        )
    
    def handle(self, *args, **options):
        if options['clean']:
            self.stdout.write('Cleaning existing collaboration data...')
            CollaborationSession.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('Cleaned collaboration data'))
        
        self.stdout.write('Creating collaboration test data...')
        
        # Get or create test users
        admin_user, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@lovable.dev',
                'first_name': 'Admin',
                'last_name': 'User',
                'is_superuser': True,
                'is_staff': True,
            }
        )
        
        test_user, _ = User.objects.get_or_create(
            username='testuser',
            defaults={
                'email': 'test@lovable.dev',
                'first_name': 'Test',
                'last_name': 'User',
            }
        )
        
        collab_user, _ = User.objects.get_or_create(
            username='collaborator',
            defaults={
                'email': 'collab@lovable.dev',
                'first_name': 'Collaborator',
                'last_name': 'User',
            }
        )
        
        # Get test project
        try:
            project = Project.objects.get(name='My First Lovable Project')
        except Project.DoesNotExist:
            self.stdout.write(self.style.ERROR('Test project not found. Run create_projects_test_data first.'))
            return
        
        # Create collaboration session
        session = CollaborationSession.objects.create(
            project=project,
            host=admin_user,
            session_id=str(uuid.uuid4()),
            is_active=True,
            max_participants=5,
            allow_anonymous=False,
            settings={
                'allow_voice_chat': True,
                'allow_screen_sharing': False,
                'auto_save_interval': 30,
                'lock_timeout': 300,
            }
        )
        
        # Add participants
        participants = []
        for i, user in enumerate([admin_user, test_user, collab_user]):
            participant = SessionParticipant.objects.create(
                session=session,
                user=user,
                display_name=user.get_full_name(),
                cursor_color=f'#{hash(user.username) % 16777215:06x}',
                is_active=True,
            )
            participants.append(participant)
        
        # Get test file
        test_file = project.files.first()
        if not test_file:
            # Create a test file if none exist
            test_file, _ = ProjectFile.objects.get_or_create(
                project=project,
                path='src/App.tsx',
                defaults={
                    'name': 'App.tsx',
                    'content': '''import React from 'react';
import './App.css';

function App() {
  return (
    <div className="App">
      <header className="App-header">
        <h1>Welcome to Lovable</h1>
        <p>Build amazing apps with AI assistance!</p>
      </header>
    </div>
  );
}

export default App;''',
                    'file_type': 'file',
                    'mime_type': 'text/typescript-jsx',
                    'size': 250,
                }
            )
        
        # Create document lock
        lock = DocumentLock.objects.create(
            file=test_file,
            session=session,
            user=admin_user,
            lock_type='edit',
            is_active=True,
            auto_release_seconds=300,
            locked_ranges=[{'start': 5, 'end': 10}],
        )
        
        # Create live cursors
        for i, participant in enumerate(participants):
            LiveCursor.objects.create(
                participant=participant,
                file=test_file,
                line=5 + i,
                column=10 + i * 5,
                is_active=True,
            )
        
        # Create collaboration events
        events_data = [
            ('join', admin_user, {'display_name': admin_user.get_full_name()}),
            ('join', test_user, {'display_name': test_user.get_full_name()}),
            ('file_open', admin_user, {'file_name': test_file.name}),
            ('lock_acquire', admin_user, {'lock_type': 'edit', 'file_name': test_file.name}),
            ('edit_start', admin_user, {'file_name': test_file.name, 'line': 5}),
            ('join', collab_user, {'display_name': collab_user.get_full_name()}),
        ]
        
        for event_type, user, data in events_data:
            CollaborationEvent.objects.create(
                session=session,
                user=user,
                event_type=event_type,
                file=test_file if 'file' in event_type else None,
                data=data,
            )
        
        # Create chat messages
        chat_messages = [
            (admin_user, 'text', 'Welcome to the collaboration session! 👋'),
            (test_user, 'text', 'Thanks! Excited to work together.'),
            (admin_user, 'text', 'I\'m working on the main App component. Let me know if you have any suggestions.'),
            (collab_user, 'text', 'Just joined! What are we building?'),
            (None, 'system', 'User "collaborator" joined the session'),
            (test_user, 'text', 'We\'re building a React app. Check out the App.tsx file.'),
        ]
        
        for user, msg_type, content in chat_messages:
            ChatMessage.objects.create(
                session=session,
                user=user,
                message_type=msg_type,
                content=content,
                file=test_file if 'App.tsx' in content else None,
            )
        
        # Create shared comments
        comments = [
            {
                'author': test_user,
                'comment_type': 'suggestion',
                'content': 'Maybe we should add some styling to make this look better?',
                'line_start': 8,
                'line_end': 8,
            },
            {
                'author': admin_user,
                'comment_type': 'general',
                'content': 'Good point! I\'ll add some CSS classes.',
                'line_start': 8,
                'line_end': 8,
            },
            {
                'author': collab_user,
                'comment_type': 'question',
                'content': 'Should we use CSS modules or styled-components?',
                'line_start': 2,
                'line_end': 2,
            },
        ]
        
        for comment_data in comments:
            SharedComment.objects.create(
                session=session,
                file=test_file,
                **comment_data
            )
        
        # Create some resolved comments
        resolved_comment = SharedComment.objects.create(
            session=session,
            file=test_file,
            author=test_user,
            comment_type='issue',
            content='This import might be unused.',
            line_start=2,
            line_end=2,
            is_resolved=True,
            resolved_by=admin_user,
            resolved_at=timezone.now(),
        )
        
        self.stdout.write(self.style.SUCCESS(f'Created collaboration test data:'))
        self.stdout.write(f'  - Session: {session.session_id}')
        self.stdout.write(f'  - Participants: {session.participants.count()}')
        self.stdout.write(f'  - Active locks: {session.document_locks.filter(is_active=True).count()}')
        self.stdout.write(f'  - Live cursors: {LiveCursor.objects.filter(participant__session=session).count()}')
        self.stdout.write(f'  - Events: {session.events.count()}')
        self.stdout.write(f'  - Chat messages: {session.chat_messages.count()}')
        self.stdout.write(f'  - Comments: {session.comments.count()}')
        
        self.stdout.write(self.style.SUCCESS('Collaboration test data created successfully!')) 