"""
AI services for integrating with various AI providers.
"""

import json
import time
import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Tuple
from decimal import Decimal
import requests

import openai
import anthropic
from django.conf import settings
from django.utils import timezone

from .models import AIProvider, AIModel, AIConversation, AIMessage, CodeGenerationRequest

logger = logging.getLogger(__name__)


class BaseAIService(ABC):
    """Abstract base class for AI service providers"""
    
    def __init__(self, api_key: str, model_config: Dict[str, Any]):
        self.api_key = api_key
        self.model_config = model_config
    
    @abstractmethod
    def generate_completion(self, messages: List[Dict], **kwargs) -> Dict[str, Any]:
        """Generate completion from AI provider"""
        pass
    
    @abstractmethod
    def estimate_tokens(self, text: str) -> int:
        """Estimate token count for text"""
        pass
    
    def calculate_cost(self, input_tokens: int, output_tokens: int, model: AIModel) -> Decimal:
        """Calculate cost based on token usage"""
        input_cost = Decimal(input_tokens) * model.cost_per_input_token
        output_cost = Decimal(output_tokens) * model.cost_per_output_token
        return input_cost + output_cost


class OllamaService(BaseAIService):
    """Ollama service implementation for local models"""
    
    def __init__(self, api_key: str, model_config: Dict[str, Any]):
        super().__init__(api_key, model_config)
        self.base_url = model_config.get('base_url', 'http://localhost:11434')
        self.model_name = model_config.get('model_id', 'deepseek-r1:14b')
    
    def generate_completion(self, messages: List[Dict], **kwargs) -> Dict[str, Any]:
        """Generate completion using Ollama API"""
        try:
            start_time = time.time()
            
            # Convert messages to Ollama format
            prompt = self._convert_messages_to_prompt(messages)
            
            payload = {
                'model': self.model_name,
                'prompt': prompt,
                'stream': False,
                'options': {
                    'temperature': kwargs.get('temperature', 0.7),
                    'top_p': kwargs.get('top_p', 0.9),
                    'max_tokens': kwargs.get('max_tokens', 2000),
                }
            }
            
            response = requests.post(
                f'{self.base_url}/api/generate',
                json=payload,
                timeout=120
            )
            response.raise_for_status()
            
            result = response.json()
            processing_time = time.time() - start_time
            
            # Estimate tokens (Ollama doesn't always provide token counts)
            input_tokens = self.estimate_tokens(prompt)
            output_tokens = self.estimate_tokens(result.get('response', ''))
            
            return {
                'content': result.get('response', ''),
                'role': 'assistant',
                'tokens_used': input_tokens + output_tokens,
                'input_tokens': input_tokens,
                'output_tokens': output_tokens,
                'processing_time': processing_time,
                'finish_reason': 'stop',
                'model': self.model_name,
            }
            
        except Exception as e:
            logger.error(f"Ollama API error: {str(e)}")
            raise Exception(f"Ollama generation failed: {str(e)}")
    
    def estimate_tokens(self, text: str) -> int:
        """Estimate token count using rough approximation"""
        # Rough approximation: 1 token ≈ 4 characters for English text
        return len(text) // 4
    
    def _convert_messages_to_prompt(self, messages: List[Dict]) -> str:
        """Convert OpenAI-style messages to a single prompt for Ollama"""
        prompt_parts = []
        
        for message in messages:
            role = message.get('role', 'user')
            content = message.get('content', '')
            
            if role == 'system':
                prompt_parts.append(f"System: {content}")
            elif role == 'user':
                prompt_parts.append(f"Human: {content}")
            elif role == 'assistant':
                prompt_parts.append(f"Assistant: {content}")
        
        # Add final prompt for assistant to respond
        if not prompt_parts or not prompt_parts[-1].startswith('Human:'):
            return '\n\n'.join(prompt_parts) + '\n\nAssistant:'
        else:
            return '\n\n'.join(prompt_parts) + '\n\nAssistant:'


class OpenAIService(BaseAIService):
    """OpenAI service implementation"""
    
    def __init__(self, api_key: str, model_config: Dict[str, Any]):
        super().__init__(api_key, model_config)
        self.client = openai.OpenAI(api_key=api_key)
    
    def generate_completion(self, messages: List[Dict], **kwargs) -> Dict[str, Any]:
        """Generate completion using OpenAI API"""
        try:
            start_time = time.time()
            
            response = self.client.chat.completions.create(
                model=self.model_config.get('model_id', 'gpt-4'),
                messages=messages,
                max_tokens=kwargs.get('max_tokens', 2000),
                temperature=kwargs.get('temperature', 0.7),
                stream=kwargs.get('stream', False),
            )
            
            processing_time = time.time() - start_time
            
            return {
                'content': response.choices[0].message.content,
                'role': 'assistant',
                'tokens_used': response.usage.total_tokens,
                'input_tokens': response.usage.prompt_tokens,
                'output_tokens': response.usage.completion_tokens,
                'processing_time': processing_time,
                'finish_reason': response.choices[0].finish_reason,
                'model': response.model,
            }
            
        except Exception as e:
            logger.error(f"OpenAI API error: {str(e)}")
            raise Exception(f"OpenAI generation failed: {str(e)}")
    
    def estimate_tokens(self, text: str) -> int:
        """Estimate token count using rough approximation"""
        # Rough approximation: 1 token ≈ 4 characters for English text
        return len(text) // 4


class AnthropicService(BaseAIService):
    """Anthropic (Claude) service implementation"""
    
    def __init__(self, api_key: str, model_config: Dict[str, Any]):
        super().__init__(api_key, model_config)
        self.client = anthropic.Anthropic(api_key=api_key)
    
    def generate_completion(self, messages: List[Dict], **kwargs) -> Dict[str, Any]:
        """Generate completion using Anthropic API"""
        try:
            start_time = time.time()
            
            # Convert messages format for Anthropic
            system_message = ""
            user_messages = []
            
            for msg in messages:
                if msg['role'] == 'system':
                    system_message = msg['content']
                else:
                    user_messages.append(msg)
            
            response = self.client.messages.create(
                model=self.model_config.get('model_id', 'claude-3-sonnet-20240229'),
                max_tokens=kwargs.get('max_tokens', 2000),
                temperature=kwargs.get('temperature', 0.7),
                system=system_message,
                messages=user_messages,
            )
            
            processing_time = time.time() - start_time
            
            return {
                'content': response.content[0].text,
                'role': 'assistant',
                'tokens_used': response.usage.input_tokens + response.usage.output_tokens,
                'input_tokens': response.usage.input_tokens,
                'output_tokens': response.usage.output_tokens,
                'processing_time': processing_time,
                'finish_reason': response.stop_reason,
                'model': response.model,
            }
            
        except Exception as e:
            logger.error(f"Anthropic API error: {str(e)}")
            raise Exception(f"Anthropic generation failed: {str(e)}")
    
    def estimate_tokens(self, text: str) -> int:
        """Estimate token count using rough approximation"""
        # Similar approximation for Claude
        return len(text) // 4


class AIServiceFactory:
    """Factory for creating AI service instances"""
    
    _services = {
        'openai': OpenAIService,
        'anthropic': AnthropicService,
        'ollama': OllamaService,
    }
    
    @classmethod
    def create_service(cls, provider_type: str, api_key: str, model_config: Dict[str, Any]) -> BaseAIService:
        """Create AI service instance"""
        service_class = cls._services.get(provider_type)
        if not service_class:
            raise ValueError(f"Unsupported provider type: {provider_type}")
        
        return service_class(api_key, model_config)


class CodeGenerationService:
    """High-level service for code generation workflows"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def generate_code(self, 
                      conversation: AIConversation, 
                      user_prompt: str,
                      context: Dict[str, Any] = None) -> AIMessage:
        """Generate code using AI conversation"""
        
        try:
            # Get user's AI settings and API key
            user_settings = conversation.user.ai_settings
            ai_model = conversation.ai_model or user_settings.default_ai_model
            
            if not ai_model:
                raise ValueError("No AI model specified")
            
            # Get API key based on provider
            api_key = self._get_api_key(user_settings, ai_model.provider.provider_type)
            if not api_key and ai_model.provider.api_key_required:
                raise ValueError(f"No API key configured for {ai_model.provider.name}")
            
            # Use dummy key for providers that don't require it
            if not api_key:
                api_key = 'not-required'
            
            # Create AI service
            model_config = {
                'model_id': ai_model.model_id,
                'max_tokens': ai_model.max_output_tokens,
                'max_context': ai_model.max_context_length,
            }
            
            ai_service = AIServiceFactory.create_service(
                ai_model.provider.provider_type,
                api_key,
                model_config
            )
            
            # Build conversation history
            messages = self._build_message_history(conversation, user_prompt, context)
            
            # Generate completion
            result = ai_service.generate_completion(messages)
            
            # Create AI message record
            ai_message = AIMessage.objects.create(
                conversation=conversation,
                role='assistant',
                content=result['content'],
                tokens_used=result['tokens_used'],
                processing_time=result['processing_time'],
            )
            
            # Update conversation stats
            conversation.total_messages += 2  # User + AI message
            conversation.total_tokens_used += result['tokens_used']
            
            # Calculate and add cost
            cost = ai_service.calculate_cost(
                result['input_tokens'],
                result['output_tokens'], 
                ai_model
            )
            conversation.total_cost += cost
            conversation.save()
            
            return ai_message
            
        except Exception as e:
            self.logger.error(f"Code generation failed: {str(e)}")
            raise
    
    def generate_project_from_prompt(self, 
                                   user, 
                                   project_prompt: str,
                                   framework: str = 'react',
                                   language: str = 'javascript') -> Dict[str, Any]:
        """Generate a complete project from a user prompt"""
        
        try:
            # Get or create conversation
            conversation = AIConversation.objects.create(
                user=user,
                title=f"Generate {framework.title()} Project",
                initial_prompt=project_prompt,
                context_data={
                    'framework': framework,
                    'language': language,
                    'type': 'full_project'
                }
            )
            
            # Build system prompt for project generation
            system_prompt = self._get_project_generation_prompt(framework, language)
            
            # Generate project structure
            messages = [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': project_prompt}
            ]
            
            # Get AI service
            user_settings = user.ai_settings
            ai_model = user_settings.default_ai_model
            api_key = self._get_api_key(user_settings, ai_model.provider.provider_type)
            
            model_config = {'model_id': ai_model.model_id}
            ai_service = AIServiceFactory.create_service(
                ai_model.provider.provider_type,
                api_key,
                model_config
            )
            
            result = ai_service.generate_completion(messages)
            
            # Parse the generated project structure
            project_data = self._parse_project_response(result['content'])
            
            return {
                'conversation': conversation,
                'project_structure': project_data,
                'tokens_used': result['tokens_used'],
                'cost': ai_service.calculate_cost(
                    result['input_tokens'],
                    result['output_tokens'],
                    ai_model
                )
            }
            
        except Exception as e:
            self.logger.error(f"Project generation failed: {str(e)}")
            raise
    
    def _get_api_key(self, user_settings, provider_type: str) -> Optional[str]:
        """Get API key for provider type"""
        if provider_type == 'openai':
            return user_settings.openai_api_key
        elif provider_type == 'anthropic':
            return user_settings.anthropic_api_key
        elif provider_type == 'google':
            return user_settings.google_api_key
        elif provider_type == 'ollama':
            return 'not-required'  # Ollama doesn't need API key
        return None
    
    def _build_message_history(self, 
                             conversation: AIConversation,
                             new_prompt: str,
                             context: Dict[str, Any] = None) -> List[Dict]:
        """Build message history for AI conversation"""
        
        messages = []
        
        # Add system message if using prompt template
        if conversation.prompt_template:
            messages.append({
                'role': 'system',
                'content': conversation.prompt_template.system_prompt
            })
        
        # Add conversation history
        for message in conversation.messages.all()[:20]:  # Limit context
            messages.append({
                'role': message.role,
                'content': message.content
            })
        
        # Add new user message
        messages.append({
            'role': 'user',
            'content': new_prompt
        })
        
        return messages
    
    def _get_project_generation_prompt(self, framework: str, language: str) -> str:
        """Get system prompt for project generation"""
        
        return f"""You are an expert {framework} developer. Generate a complete, production-ready project based on the user's requirements.

Requirements:
- Framework: {framework}
- Language: {language}
- Generate clean, modern, well-structured code
- Include proper file structure
- Add appropriate dependencies
- Include README with setup instructions
- Follow best practices and conventions

Output the response as JSON with this structure:
{{
    "project_name": "project-name",
    "description": "Project description",
    "files": {{
        "path/to/file.js": {{
            "content": "file content here",
            "type": "file"
        }},
        "src/": {{
            "type": "directory"
        }}
    }},
    "dependencies": {{}},
    "scripts": {{}},
    "setup_instructions": "Step by step setup"
}}

Generate complete, functional code. Be thorough and professional."""
    
    def _parse_project_response(self, response_content: str) -> Dict[str, Any]:
        """Parse AI response into project structure"""
        try:
            # Try to extract JSON from response
            json_start = response_content.find('{')
            json_end = response_content.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_content = response_content[json_start:json_end]
                return json.loads(json_content)
            else:
                # Fallback: create basic structure
                return {
                    'project_name': 'generated-project',
                    'description': 'AI Generated Project',
                    'files': {
                        'README.md': {
                            'content': '# Generated Project\n\n' + response_content,
                            'type': 'file'
                        }
                    }
                }
        
        except json.JSONDecodeError:
            # Fallback for non-JSON responses
            return {
                'project_name': 'generated-project',
                'description': 'AI Generated Project',
                'files': {
                    'README.md': {
                        'content': '# Generated Project\n\n' + response_content,
                        'type': 'file'
                    }
                }
            }
    
    def _update_user_usage(self, user_settings, tokens_used: int, cost: Decimal):
        """Update user usage tracking"""
        today = timezone.now().date()
        
        # Reset counters if it's a new day/month
        if user_settings.last_reset_date != today:
            if user_settings.last_reset_date.month != today.month:
                user_settings.tokens_used_month = 0
                user_settings.spend_this_month = Decimal('0.0')
            
            user_settings.tokens_used_today = 0
            user_settings.last_reset_date = today
        
        # Update usage
        user_settings.tokens_used_today += tokens_used
        user_settings.tokens_used_month += tokens_used
        user_settings.spend_this_month += cost
        user_settings.save()


# Utility functions

def get_available_models(user) -> List[AIModel]:
    """Get available AI models for user"""
    user_settings = getattr(user, 'ai_settings', None)
    if not user_settings:
        return AIModel.objects.filter(is_available=True)[:5]
    
    # Filter based on user's API keys
    available_providers = []
    if user_settings.openai_api_key:
        available_providers.append('openai')
    if user_settings.anthropic_api_key:
        available_providers.append('anthropic')
    if user_settings.google_api_key:
        available_providers.append('google')
    
    if not available_providers:
        return AIModel.objects.filter(is_available=True)[:5]
    
    return AIModel.objects.filter(
        provider__provider_type__in=available_providers,
        is_available=True
    ).order_by('-is_default', '-quality_score')


def create_default_prompt_templates():
    """Create default prompt templates for common tasks"""
    
    templates = [
        {
            'name': 'React Component Generator',
            'template_type': 'component_generation',
            'description': 'Generate React functional components with hooks',
            'system_prompt': 'You are an expert React developer. Generate clean, modern React components using functional components and hooks.',
            'user_prompt_template': 'Create a {component_type} component called {name} that {description}. Use {styling} for styling.',
            'variables': ['component_type', 'name', 'description', 'styling'],
            'frameworks': ['react', 'next.js'],
            'languages': ['javascript', 'typescript'],
        },
        {
            'name': 'Full Stack App Generator',
            'template_type': 'project_generation',
            'description': 'Generate complete full-stack applications',
            'system_prompt': 'You are a full-stack developer expert. Create complete, production-ready applications with proper architecture.',
            'user_prompt_template': 'Create a {app_type} application that {description}. Use {frontend_framework} for frontend and {backend_framework} for backend.',
            'variables': ['app_type', 'description', 'frontend_framework', 'backend_framework'],
            'frameworks': ['react', 'vue', 'django', 'express'],
            'languages': ['javascript', 'typescript', 'python'],
        }
    ]
    
    for template_data in templates:
        PromptTemplate.objects.get_or_create(
            name=template_data['name'],
            defaults=template_data
        ) 