# Low-Level Technical Specifications - Django Backend

## 🏗️ Django Backend Architecture

### Core Django Configuration

#### Project Structure
```
lovable_clone/
├── config/                 # Django settings and configuration
│   ├── settings/
│   │   ├── base.py        # Common settings
│   │   ├── development.py # Development settings
│   │   ├── production.py  # Production settings
│   │   └── testing.py     # Test settings
│   ├── urls.py            # Root URL configuration
│   ├── wsgi.py           # WSGI application
│   └── asgi.py           # ASGI application for WebSockets
├── apps/                  # Django applications
│   ├── ai_engine/        # AI code generation service
│   ├── projects/         # Project management
│   ├── collaboration/    # Real-time collaboration
│   ├── deployment/       # Deployment management
│   ├── users/           # User management
│   └── common/          # Shared utilities
├── static/              # Static files
├── media/               # User uploads
├── templates/           # Django templates
└── requirements/        # Dependencies
    ├── base.txt
    ├── development.txt
    └── production.txt
```

#### Django Settings Architecture
```python
# config/settings/base.py
import os
from pathlib import Path
from decouple import config

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Core Django Apps
DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

# Third Party Apps
THIRD_PARTY_APPS = [
    'rest_framework',
    'rest_framework.authtoken',
    'django_celery_beat',
    'django_celery_results',
    'channels',
    'corsheaders',
    'django_extensions',
    'drf_spectacular',
]

# Local Apps
LOCAL_APPS = [
    'apps.users',
    'apps.ai_engine',
    'apps.projects',
    'apps.collaboration',
    'apps.deployment',
    'apps.common',
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS
```

### 🤖 AI Engine Service Implementation

#### Core AI Models
```python
# apps/ai_engine/models.py
from django.db import models
from django.contrib.auth import get_user_model
import uuid

User = get_user_model()

class AIProvider(models.Model):
    """AI service providers (OpenAI, Anthropic, etc.)"""
    name = models.CharField(max_length=100)
    api_endpoint = models.URLField()
    is_active = models.BooleanField(default=True)
    priority = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['priority']

class AIConversation(models.Model):
    """Tracks AI conversations and context"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    total_tokens_used = models.IntegerField(default=0)
    
class AIMessage(models.Model):
    """Individual messages in AI conversations"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    conversation = models.ForeignKey(AIConversation, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=20, choices=[
        ('user', 'User'),
        ('assistant', 'Assistant'),
        ('system', 'System')
    ])
    content = models.TextField()
    metadata = models.JSONField(default=dict)  # Store tokens, model info, etc.
    created_at = models.DateTimeField(auto_now_add=True)
    
class GeneratedCode(models.Model):
    """Stores generated code from AI"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    conversation = models.ForeignKey(AIConversation, on_delete=models.CASCADE)
    message = models.ForeignKey(AIMessage, on_delete=models.CASCADE)
    file_path = models.CharField(max_length=500)
    file_content = models.TextField()
    language = models.CharField(max_length=50)
    status = models.CharField(max_length=20, choices=[
        ('generated', 'Generated'),
        ('applied', 'Applied'),
        ('rejected', 'Rejected')
    ], default='generated')
    created_at = models.DateTimeField(auto_now_add=True)
```

#### AI Service Layer
```python
# apps/ai_engine/services/ai_service.py
from typing import Dict, List, Optional, Tuple
from abc import ABC, abstractmethod
import openai
import anthropic
from django.conf import settings
from ..models import AIProvider, AIConversation, AIMessage

class BaseAIService(ABC):
    """Abstract base class for AI services"""
    
    @abstractmethod
    async def generate_code(self, prompt: str, context: Dict) -> Dict:
        pass
    
    @abstractmethod
    async def chat_completion(self, messages: List[Dict]) -> Dict:
        pass

class OpenAIService(BaseAIService):
    """OpenAI GPT integration"""
    
    def __init__(self):
        self.client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = "gpt-4-turbo-preview"
    
    async def generate_code(self, prompt: str, context: Dict) -> Dict:
        """Generate code based on user prompt and project context"""
        system_prompt = self._build_system_prompt(context)
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]
        
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.7,
            max_tokens=4000,
            response_format={"type": "json_object"}
        )
        
        return self._parse_code_response(response)
    
    def _build_system_prompt(self, context: Dict) -> str:
        """Build system prompt with project context"""
        return f"""
        You are an expert Django developer helping to generate production-ready code.
        
        Project Context:
        - Framework: Django {context.get('django_version', '5.0')}
        - Database: PostgreSQL
        - Frontend: React with TypeScript
        - Architecture: REST API with DRF
        
        Current Project Structure:
        {context.get('project_structure', '')}
        
        Generate clean, secure, and well-documented code following Django best practices.
        Always include proper error handling, validation, and tests.
        
        Response Format:
        {{
            "files": [
                {{
                    "path": "path/to/file.py",
                    "content": "file content here",
                    "description": "what this file does"
                }}
            ],
            "explanation": "explanation of the generated code",
            "next_steps": ["step 1", "step 2"]
        }}
        """
    
    def _parse_code_response(self, response) -> Dict:
        """Parse and validate AI response"""
        import json
        content = response.choices[0].message.content
        
        try:
            parsed = json.loads(content)
            return {
                'success': True,
                'data': parsed,
                'tokens_used': response.usage.total_tokens
            }
        except json.JSONDecodeError:
            return {
                'success': False,
                'error': 'Invalid JSON response from AI',
                'raw_content': content
            }

class AnthropicService(BaseAIService):
    """Anthropic Claude integration"""
    
    def __init__(self):
        self.client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.model = "claude-3-sonnet-20240229"
    
    async def generate_code(self, prompt: str, context: Dict) -> Dict:
        """Generate code using Claude"""
        system_prompt = self._build_system_prompt(context)
        
        response = await self.client.messages.create(
            model=self.model,
            max_tokens=4000,
            temperature=0.7,
            system=system_prompt,
            messages=[{"role": "user", "content": prompt}]
        )
        
        return self._parse_code_response(response)

class AIServiceFactory:
    """Factory for creating AI service instances"""
    
    @staticmethod
    def get_service(provider_name: str = None) -> BaseAIService:
        if provider_name is None:
            # Get default active provider
            provider = AIProvider.objects.filter(is_active=True).first()
            provider_name = provider.name if provider else 'openai'
        
        if provider_name.lower() == 'openai':
            return OpenAIService()
        elif provider_name.lower() == 'anthropic':
            return AnthropicService()
        else:
            raise ValueError(f"Unsupported AI provider: {provider_name}")
```

#### AI Engine Views and API
```python
# apps/ai_engine/views.py
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .services.ai_service import AIServiceFactory
from .models import AIConversation, AIMessage
from .tasks import generate_code_async
from apps.projects.models import Project

@api_view(['POST'])
@permission_classes([IsAuthenticated])
async def generate_code(request):
    """Generate code from natural language prompt"""
    prompt = request.data.get('prompt')
    project_id = request.data.get('project_id')
    
    if not prompt or not project_id:
        return Response(
            {'error': 'Prompt and project_id are required'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    project = get_object_or_404(Project, id=project_id, user=request.user)
    
    # Create or get conversation
    conversation, created = AIConversation.objects.get_or_create(
        user=request.user,
        project=project,
        defaults={'title': prompt[:100]}
    )
    
    # Save user message
    user_message = AIMessage.objects.create(
        conversation=conversation,
        role='user',
        content=prompt
    )
    
    # Queue AI generation task
    task = generate_code_async.delay(
        conversation.id, 
        user_message.id, 
        prompt, 
        project.get_context()
    )
    
    return Response({
        'conversation_id': conversation.id,
        'message_id': user_message.id,
        'task_id': task.id,
        'status': 'processing'
    }, status=status.HTTP_202_ACCEPTED)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_conversation(request, conversation_id):
    """Get AI conversation history"""
    conversation = get_object_or_404(
        AIConversation, 
        id=conversation_id, 
        user=request.user
    )
    
    messages = conversation.messages.all().order_by('created_at')
    
    return Response({
        'conversation': {
            'id': conversation.id,
            'title': conversation.title,
            'created_at': conversation.created_at,
            'total_tokens_used': conversation.total_tokens_used
        },
        'messages': [
            {
                'id': msg.id,
                'role': msg.role,
                'content': msg.content,
                'metadata': msg.metadata,
                'created_at': msg.created_at
            } for msg in messages
        ]
    })
```

#### Async Task Processing
```python
# apps/ai_engine/tasks.py
from celery import shared_task
from django.db import transaction
from .models import AIConversation, AIMessage, GeneratedCode
from .services.ai_service import AIServiceFactory
import logging

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3)
def generate_code_async(self, conversation_id, user_message_id, prompt, context):
    """Async task for AI code generation"""
    try:
        conversation = AIConversation.objects.get(id=conversation_id)
        user_message = AIMessage.objects.get(id=user_message_id)
        
        # Get AI service
        ai_service = AIServiceFactory.get_service()
        
        # Generate code
        result = ai_service.generate_code(prompt, context)
        
        if result['success']:
            with transaction.atomic():
                # Save AI response
                ai_message = AIMessage.objects.create(
                    conversation=conversation,
                    role='assistant',
                    content=result['data']['explanation'],
                    metadata={
                        'tokens_used': result['tokens_used'],
                        'model': ai_service.model
                    }
                )
                
                # Save generated files
                for file_data in result['data']['files']:
                    GeneratedCode.objects.create(
                        conversation=conversation,
                        message=ai_message,
                        file_path=file_data['path'],
                        file_content=file_data['content'],
                        language=file_data.get('language', 'python')
                    )
                
                # Update conversation tokens
                conversation.total_tokens_used += result['tokens_used']
                conversation.save()
                
                logger.info(f"Code generated successfully for conversation {conversation_id}")
                return {'status': 'success', 'message_id': ai_message.id}
        
        else:
            logger.error(f"AI generation failed: {result['error']}")
            return {'status': 'error', 'error': result['error']}
            
    except Exception as exc:
        logger.error(f"Task failed: {exc}")
        if self.request.retries < self.max_retries:
            raise self.retry(countdown=60, exc=exc)
        return {'status': 'failed', 'error': str(exc)}
```

This covers the first chunk focusing on Django backend architecture and AI engine service. The next chunk will cover project management, database models, and API design. 