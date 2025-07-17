"""
Views for AI Engine app.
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

from apps.projects.models import Project, ProjectFile
from .models import (
    AIProvider, AIModel, PromptTemplate, AIConversation,
    AIMessage, CodeGenerationRequest, UserAISettings
)
from .serializers import (
    AIProviderSerializer, AIModelSerializer, PromptTemplateSerializer,
    AIConversationListSerializer, AIConversationDetailSerializer,
    AIConversationCreateSerializer, AIMessageSerializer,
    CodeGenerationRequestSerializer, UserAISettingsSerializer,
    UserAISettingsUpdateSerializer, ChatMessageSerializer,
    ProjectGenerationRequestSerializer, CodeAnalysisRequestSerializer
)
from .services import CodeGenerationService, get_available_models


class AIProviderViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for AI providers (read-only)"""
    
    queryset = AIProvider.objects.filter(status='active')
    serializer_class = AIProviderSerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_fields = ['provider_type', 'status']
    search_fields = ['name', 'description']


class AIModelViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for AI models (read-only)"""
    
    serializer_class = AIModelSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['provider__provider_type', 'is_available', 'is_default']
    search_fields = ['name', 'model_id']
    ordering_fields = ['quality_score', 'speed_score', 'created_at']
    ordering = ['-is_default', '-quality_score']
    
    def get_queryset(self):
        """Get available models for the user"""
        if self.request.user.is_authenticated:
            return get_available_models(self.request.user)
        return AIModel.objects.filter(is_available=True)[:5]


class PromptTemplateViewSet(viewsets.ModelViewSet):
    """ViewSet for prompt templates"""
    
    serializer_class = PromptTemplateSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['template_type', 'is_public', 'is_featured']
    search_fields = ['name', 'description']
    ordering_fields = ['use_count', 'success_rate', 'created_at']
    ordering = ['-is_featured', '-use_count']
    
    def get_queryset(self):
        """Get templates user can access"""
        user = self.request.user
        return PromptTemplate.objects.filter(
            Q(is_public=True) | Q(created_by=user)
        )
    
    def perform_create(self, serializer):
        """Set current user as creator"""
        serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def use_template(self, request, pk=None):
        """Use a template to start a conversation"""
        template = self.get_object()
        
        # Create new conversation with this template
        conversation_data = {
            'title': f"Using {template.name}",
            'prompt_template': template.id,
            'initial_prompt': request.data.get('prompt', ''),
            'context_data': request.data.get('context', {}),
        }
        
        serializer = AIConversationCreateSerializer(
            data=conversation_data,
            context={'request': request}
        )
        
        if serializer.is_valid():
            conversation = serializer.save()
            return Response(
                AIConversationDetailSerializer(conversation).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AIConversationViewSet(viewsets.ModelViewSet):
    """ViewSet for AI conversations"""
    
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'project']
    search_fields = ['title', 'initial_prompt']
    ordering_fields = ['created_at', 'updated_at', 'total_cost']
    ordering = ['-updated_at']
    
    def get_queryset(self):
        """Get user's conversations"""
        return AIConversation.objects.filter(user=self.request.user)
    
    def get_serializer_class(self):
        """Return appropriate serializer"""
        if self.action == 'list':
            return AIConversationListSerializer
        elif self.action == 'create':
            return AIConversationCreateSerializer
        else:
            return AIConversationDetailSerializer
    
    def perform_create(self, serializer):
        """Create conversation for current user"""
        serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def send_message(self, request, pk=None):
        """Send a message in the conversation"""
        conversation = self.get_object()
        message_data = request.data.get('message', '')
        
        if not message_data:
            return Response(
                {'error': 'Message content is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Create user message
            user_message = AIMessage.objects.create(
                conversation=conversation,
                role='user',
                content=message_data
            )
            
            # Generate AI response (async in production)
            code_service = CodeGenerationService()
            ai_message = code_service.generate_code(
                conversation=conversation,
                user_prompt=message_data,
                context=request.data.get('context', {})
            )
            
            # Return both messages
            return Response({
                'user_message': AIMessageSerializer(user_message).data,
                'ai_message': AIMessageSerializer(ai_message).data,
                'conversation_stats': {
                    'total_messages': conversation.total_messages,
                    'total_tokens': conversation.total_tokens_used,
                    'total_cost': str(conversation.total_cost)
                }
            })
            
        except Exception as e:
            return Response(
                {'error': f'Failed to generate response: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['get'])
    def messages(self, request, pk=None):
        """Get conversation messages"""
        conversation = self.get_object()
        messages = conversation.messages.all()
        serializer = AIMessageSerializer(messages, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def generate_component(self, request):
        """Generate a React component using AI"""
        try:
            data = request.data
            component_name = data.get('component_name', '').strip()
            description = data.get('description', '')
            props = data.get('props', {})
            style = data.get('style', 'material-ui')
            is_typescript = data.get('typescript', True)
            component_type = data.get('component_type', 'functional')
            
            if not component_name:
                return Response(
                    {'error': 'Component name is required'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Build AI prompt for component generation
            prompt = self._build_component_generation_prompt(
                component_name, description, props, style, is_typescript, component_type
            )
            
            # Create a temporary conversation for component generation
            conversation = AIConversation.objects.create(
                user=request.user,
                title=f"Generate {component_name} Component",
                initial_prompt=prompt
            )
            
            # Generate using AI service
            code_service = CodeGenerationService()
            ai_message = code_service.generate_code(
                conversation=conversation,
                user_prompt=prompt,
                context={
                    'type': 'component_generation',
                    'component_name': component_name,
                    'style': style,
                    'typescript': is_typescript
                }
            )
            
            # Parse and structure the response
            generated_files = self._parse_component_response(
                ai_message.content, component_name, is_typescript
            )
            
            return Response({
                'success': True,
                'component_name': component_name,
                'files': generated_files,
                'conversation_id': str(conversation.id),
                'metadata': {
                    'typescript': is_typescript,
                    'style': style,
                    'component_type': component_type,
                    'tokens_used': ai_message.tokens_used,
                    'processing_time': float(ai_message.processing_time)
                }
            })
            
        except Exception as e:
            return Response(
                {'error': f'Failed to generate component: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def _build_component_generation_prompt(self, name, description, props, style, is_typescript, component_type):
        """Build AI prompt for component generation"""
        
        file_extension = "tsx" if is_typescript else "jsx"
        
        prompt = f"""Generate a modern React {component_type} component with the following specifications:

Component Name: {name}
Description: {description or f"A reusable {name} component"}
Language: {"TypeScript" if is_typescript else "JavaScript"}
Styling: {style}

"""
        
        if props:
            prompt += "Expected Props:\n"
            for prop_name, prop_info in props.items():
                if isinstance(prop_info, dict):
                    prop_type = prop_info.get('type', 'any')
                    required = prop_info.get('required', False)
                    prompt += f"- {prop_name}: {prop_type} {'(required)' if required else '(optional)'}\n"
                else:
                    prompt += f"- {prop_name}: {prop_info}\n"
            prompt += "\n"

        prompt += f"""Requirements:
1. Use modern React best practices with functional components and hooks
2. Include proper TypeScript interfaces and types (if TypeScript)
3. Add comprehensive JSDoc comments
4. Implement accessibility features (ARIA attributes)
5. Include error handling and validation
6. Use {style} for styling consistently
7. Make the component reusable and customizable
8. Include proper prop validation
9. Follow React best practices for performance

Generate a complete, production-ready React component that is well-documented, accessible, and follows all best practices.
"""
        
        return prompt

    def _parse_component_response(self, ai_response, component_name, is_typescript):
        """Parse AI response and extract generated component files"""
        file_extension = "tsx" if is_typescript else "jsx"
        
        return {
            "component": {
                "filename": f"{component_name}.{file_extension}",
                "content": ai_response
            },
            "index": {
                "filename": f"index.{file_extension}",
                "content": f"export {{ default }} from './{component_name}';\nexport * from './{component_name}';\n"
            }
        }


class CodeGenerationRequestViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for code generation requests (read-only)"""
    
    serializer_class = CodeGenerationRequestSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['request_type', 'status', 'project']
    ordering_fields = ['created_at', 'processing_time', 'cost']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Get user's generation requests"""
        return CodeGenerationRequest.objects.filter(
            conversation__user=self.request.user
        )


class UserAISettingsView(APIView):
    """View for managing user AI settings"""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get user's AI settings"""
        settings, created = UserAISettings.objects.get_or_create(
            user=request.user
        )
        serializer = UserAISettingsSerializer(settings)
        return Response(serializer.data)
    
    def patch(self, request):
        """Update user's AI settings"""
        settings, created = UserAISettings.objects.get_or_create(
            user=request.user
        )
        
        serializer = UserAISettingsUpdateSerializer(
            settings,
            data=request.data,
            partial=True
        )
        
        if serializer.is_valid():
            serializer.save()
            # Return updated settings
            updated_settings = UserAISettingsSerializer(settings)
            return Response(updated_settings.data)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ChatView(APIView):
    """Simple chat interface for AI interactions"""
    
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Send a chat message to AI"""
        serializer = ChatMessageSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        
        try:
            # Get or create conversation
            if data.get('conversation_id'):
                conversation = get_object_or_404(
                    AIConversation,
                    id=data['conversation_id'],
                    user=request.user
                )
            else:
                # Create new conversation
                project = None
                if data.get('project_id'):
                    project = get_object_or_404(
                        Project,
                        id=data['project_id'],
                        owner=request.user
                    )
                
                conversation = AIConversation.objects.create(
                    user=request.user,
                    project=project,
                    title="Chat Session",
                    initial_prompt=data['message'],
                    context_data=data.get('context', {})
                )
            
            # Generate AI response
            code_service = CodeGenerationService()
            ai_message = code_service.generate_code(
                conversation=conversation,
                user_prompt=data['message'],
                context=data.get('context', {})
            )
            
            return Response({
                'conversation_id': str(conversation.id),
                'message': ai_message.content,
                'tokens_used': ai_message.tokens_used,
                'processing_time': float(ai_message.processing_time),
            })
            
        except Exception as e:
            return Response(
                {'error': f'Chat failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ProjectGenerationView(APIView):
    """View for generating complete projects"""
    
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Generate a new project using AI"""
        serializer = ProjectGenerationRequestSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        
        try:
            # Generate project using AI
            code_service = CodeGenerationService()
            result = code_service.generate_project_from_prompt(
                user=request.user,
                project_prompt=data['description'],
                framework=data['framework'],
                language=data['language']
            )
            
            # Create actual project
            from apps.projects.models import Project, ProjectFile, ProjectSettings
            
            project = Project.objects.create(
                owner=request.user,
                name=data.get('project_name', result['project_structure'].get('project_name', 'AI Generated Project')),
                description=result['project_structure'].get('description', data['description']),
                framework=data['framework'],
                language=data['language'],
                project_type='web',
                ai_prompt=data['description'],
                ai_model=result['conversation'].ai_model.name if result['conversation'].ai_model else 'Unknown',
                generation_metadata={
                    'tokens_used': result['tokens_used'],
                    'cost': str(result['cost']),
                    'conversation_id': str(result['conversation'].id)
                }
            )
            
            # Create project settings
            ProjectSettings.objects.create(project=project)
            
            # Create files from generated structure
            files_created = []
            for file_path, file_data in result['project_structure'].get('files', {}).items():
                if isinstance(file_data, dict) and file_data.get('type') == 'file':
                    project_file = ProjectFile.objects.create(
                        project=project,
                        name=file_path.split('/')[-1],
                        path=file_path,
                        content=file_data.get('content', ''),
                        file_type='file',
                        is_generated=True
                    )
                    files_created.append(file_path)
            
            return Response({
                'project_id': str(project.id),
                'project_name': project.name,
                'conversation_id': str(result['conversation'].id),
                'files_created': files_created,
                'tokens_used': result['tokens_used'],
                'cost': str(result['cost']),
                'message': f"Successfully generated {project.name} with {len(files_created)} files!"
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response(
                {'error': f'Project generation failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CodeAnalysisView(APIView):
    """View for analyzing code with AI"""
    
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Analyze code using AI"""
        serializer = CodeAnalysisRequestSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        
        try:
            # Create conversation for analysis
            conversation = AIConversation.objects.create(
                user=request.user,
                title=f"Code {data['analysis_type'].title()}",
                initial_prompt=f"Analyze this code for {data['analysis_type']}",
                context_data={
                    'analysis_type': data['analysis_type'],
                    'language': data.get('language', ''),
                    'context': data.get('context', '')
                }
            )
            
            # Build analysis prompt
            analysis_prompts = {
                'review': "Please review this code and provide suggestions for improvement, potential bugs, and best practices.",
                'optimize': "Please analyze this code and suggest optimizations for better performance, readability, and maintainability.",
                'debug': "Please analyze this code and identify potential bugs, issues, or problems.",
                'explain': "Please explain what this code does, how it works, and document its functionality.",
                'test': "Please generate comprehensive unit tests for this code.",
                'document': "Please generate documentation for this code including docstrings and comments."
            }
            
            prompt = f"{analysis_prompts.get(data['analysis_type'], 'Please analyze this code:')}\n\nCode:\n```{data.get('language', '')}\n{data['code']}\n```"
            
            if data.get('context'):
                prompt += f"\n\nAdditional context: {data['context']}"
            
            # Generate analysis
            code_service = CodeGenerationService()
            ai_message = code_service.generate_code(
                conversation=conversation,
                user_prompt=prompt
            )
            
            return Response({
                'analysis': ai_message.content,
                'analysis_type': data['analysis_type'],
                'tokens_used': ai_message.tokens_used,
                'processing_time': float(ai_message.processing_time),
                'conversation_id': str(conversation.id)
            })
            
        except Exception as e:
            return Response(
                {'error': f'Code analysis failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AIStatsView(APIView):
    """View for AI usage statistics"""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get user's AI usage statistics"""
        user = request.user
        
        # Get conversation stats
        conversations = AIConversation.objects.filter(user=user)
        total_conversations = conversations.count()
        total_tokens = sum(conv.total_tokens_used for conv in conversations)
        total_cost = sum(conv.total_cost for conv in conversations)
        
        # Get generation stats
        generation_requests = CodeGenerationRequest.objects.filter(
            conversation__user=user
        )
        
        # Get recent activity
        recent_conversations = conversations.order_by('-updated_at')[:5]
        
        return Response({
            'total_conversations': total_conversations,
            'total_tokens_used': total_tokens,
            'total_cost': str(total_cost),
            'total_generations': generation_requests.count(),
            'successful_generations': generation_requests.filter(status='completed').count(),
            'recent_conversations': AIConversationListSerializer(
                recent_conversations, many=True
            ).data,
            'usage_this_month': {
                'tokens': getattr(user, 'ai_settings', None) and user.ai_settings.tokens_used_month or 0,
                'cost': str(getattr(user, 'ai_settings', None) and user.ai_settings.spend_this_month or 0),
            }
        }) 