"""
Serializers for AI Engine app.
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model

from .models import (
    AIProvider, AIModel, PromptTemplate, AIConversation,
    AIMessage, CodeGenerationRequest, UserAISettings
)

User = get_user_model()


class AIProviderSerializer(serializers.ModelSerializer):
    """Serializer for AI providers"""
    
    class Meta:
        model = AIProvider
        fields = [
            'id', 'name', 'provider_type', 'status', 'max_tokens',
            'supports_streaming', 'supports_function_calling',
            'rate_limit_per_minute', 'description', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class AIModelSerializer(serializers.ModelSerializer):
    """Serializer for AI models"""
    
    provider_name = serializers.CharField(source='provider.name', read_only=True)
    provider_type = serializers.CharField(source='provider.provider_type', read_only=True)
    
    class Meta:
        model = AIModel
        fields = [
            'id', 'name', 'model_id', 'provider', 'provider_name', 'provider_type',
            'capabilities', 'max_context_length', 'max_output_tokens',
            'is_default', 'is_available', 'quality_score', 'speed_score',
            'created_at'
        ]
        read_only_fields = ['id', 'provider_name', 'provider_type', 'created_at']


class PromptTemplateSerializer(serializers.ModelSerializer):
    """Serializer for prompt templates"""
    
    creator_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = PromptTemplate
        fields = [
            'id', 'name', 'template_type', 'description', 'system_prompt',
            'user_prompt_template', 'variables', 'frameworks', 'languages',
            'use_count', 'success_rate', 'is_public', 'is_featured',
            'creator_username', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'use_count', 'success_rate', 'creator_username',
            'created_at', 'updated_at'
        ]
    
    def create(self, validated_data):
        """Create prompt template with current user as creator"""
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class AIMessageSerializer(serializers.ModelSerializer):
    """Serializer for AI messages"""
    
    class Meta:
        model = AIMessage
        fields = [
            'id', 'role', 'content', 'tokens_used', 'processing_time',
            'function_call', 'created_at'
        ]
        read_only_fields = ['id', 'tokens_used', 'processing_time', 'created_at']


class AIConversationListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for conversation lists"""
    
    ai_model_name = serializers.CharField(source='ai_model.name', read_only=True)
    project_name = serializers.CharField(source='project.name', read_only=True)
    message_count = serializers.SerializerMethodField()
    
    class Meta:
        model = AIConversation
        fields = [
            'id', 'title', 'status', 'ai_model_name', 'project_name',
            'total_messages', 'total_tokens_used', 'total_cost',
            'message_count', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'ai_model_name', 'project_name', 'total_messages',
            'total_tokens_used', 'total_cost', 'message_count',
            'created_at', 'updated_at'
        ]
    
    def get_message_count(self, obj):
        """Get number of messages in conversation"""
        return obj.messages.count()


class AIConversationDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for conversations"""
    
    ai_model_details = AIModelSerializer(source='ai_model', read_only=True)
    prompt_template_details = PromptTemplateSerializer(source='prompt_template', read_only=True)
    messages = AIMessageSerializer(many=True, read_only=True)
    project_name = serializers.CharField(source='project.name', read_only=True)
    recent_messages = serializers.SerializerMethodField()
    
    class Meta:
        model = AIConversation
        fields = [
            'id', 'title', 'status', 'initial_prompt', 'context_data',
            'ai_model', 'ai_model_details', 'prompt_template', 'prompt_template_details',
            'project', 'project_name', 'total_messages', 'total_tokens_used',
            'total_cost', 'session_metadata', 'messages', 'recent_messages',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'ai_model_details', 'prompt_template_details', 'project_name',
            'total_messages', 'total_tokens_used', 'total_cost', 'messages',
            'recent_messages', 'created_at', 'updated_at'
        ]
    
    def get_recent_messages(self, obj):
        """Get last 10 messages"""
        recent = obj.messages.all().order_by('-created_at')[:10]
        return AIMessageSerializer(recent, many=True).data


class AIConversationCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating conversations"""
    
    class Meta:
        model = AIConversation
        fields = [
            'title', 'initial_prompt', 'project', 'ai_model',
            'prompt_template', 'context_data'
        ]
    
    def create(self, validated_data):
        """Create conversation with current user"""
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class CodeGenerationRequestSerializer(serializers.ModelSerializer):
    """Serializer for code generation requests"""
    
    conversation_title = serializers.CharField(source='conversation.title', read_only=True)
    project_name = serializers.CharField(source='project.name', read_only=True)
    
    class Meta:
        model = CodeGenerationRequest
        fields = [
            'id', 'request_type', 'status', 'description', 'target_path',
            'framework', 'language', 'generation_params', 'generated_code',
            'generated_files', 'error_message', 'processing_time',
            'tokens_used', 'cost', 'conversation_title', 'project_name',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'status', 'generated_code', 'generated_files', 'error_message',
            'processing_time', 'tokens_used', 'cost', 'conversation_title',
            'project_name', 'created_at', 'updated_at'
        ]


class UserAISettingsSerializer(serializers.ModelSerializer):
    """Serializer for user AI settings"""
    
    default_model_name = serializers.CharField(source='default_ai_model.name', read_only=True)
    usage_percentage = serializers.SerializerMethodField()
    spend_percentage = serializers.SerializerMethodField()
    
    class Meta:
        model = UserAISettings
        fields = [
            'id', 'default_ai_model', 'default_model_name', 'preferred_framework',
            'preferred_language', 'daily_token_limit', 'monthly_spend_limit',
            'tokens_used_today', 'tokens_used_month', 'spend_this_month',
            'usage_percentage', 'spend_percentage', 'enable_code_review',
            'enable_auto_suggestions', 'enable_cost_warnings', 'last_reset_date',
            'updated_at'
        ]
        read_only_fields = [
            'id', 'default_model_name', 'tokens_used_today', 'tokens_used_month',
            'spend_this_month', 'usage_percentage', 'spend_percentage',
            'last_reset_date', 'updated_at'
        ]
    
    def get_usage_percentage(self, obj):
        """Get percentage of daily token limit used"""
        if obj.daily_token_limit == 0:
            return 0
        return min(100, (obj.tokens_used_today / obj.daily_token_limit) * 100)
    
    def get_spend_percentage(self, obj):
        """Get percentage of monthly spend limit used"""
        if obj.monthly_spend_limit == 0:
            return 0
        return min(100, float((obj.spend_this_month / obj.monthly_spend_limit) * 100))


class UserAISettingsUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating user AI settings"""
    
    # API keys are write-only for security
    openai_api_key = serializers.CharField(write_only=True, required=False, allow_blank=True)
    anthropic_api_key = serializers.CharField(write_only=True, required=False, allow_blank=True)
    google_api_key = serializers.CharField(write_only=True, required=False, allow_blank=True)
    
    class Meta:
        model = UserAISettings
        fields = [
            'openai_api_key', 'anthropic_api_key', 'google_api_key',
            'default_ai_model', 'preferred_framework', 'preferred_language',
            'daily_token_limit', 'monthly_spend_limit', 'enable_code_review',
            'enable_auto_suggestions', 'enable_cost_warnings'
        ]
    
    def update(self, instance, validated_data):
        """Update settings with API key encryption"""
        # In a real implementation, you'd encrypt the API keys here
        return super().update(instance, validated_data)


class ChatMessageSerializer(serializers.Serializer):
    """Serializer for chat message input"""
    
    message = serializers.CharField(max_length=10000)
    conversation_id = serializers.UUIDField(required=False)
    project_id = serializers.UUIDField(required=False)
    ai_model_id = serializers.UUIDField(required=False)
    context = serializers.JSONField(required=False, default=dict)
    
    def validate(self, attrs):
        """Validate chat message data"""
        if not attrs.get('conversation_id') and not attrs.get('project_id'):
            raise serializers.ValidationError(
                "Either conversation_id or project_id must be provided"
            )
        return attrs


class ProjectGenerationRequestSerializer(serializers.Serializer):
    """Serializer for project generation requests"""
    
    description = serializers.CharField(max_length=2000)
    project_name = serializers.CharField(max_length=200, required=False)
    framework = serializers.CharField(max_length=100, default='react')
    language = serializers.CharField(max_length=50, default='javascript')
    features = serializers.ListField(
        child=serializers.CharField(max_length=100),
        required=False,
        default=list
    )
    ai_model_id = serializers.UUIDField(required=False)
    
    def validate_framework(self, value):
        """Validate framework choice"""
        supported_frameworks = [
            'react', 'vue', 'angular', 'next.js', 'nuxt.js',
            'django', 'flask', 'express', 'fastapi'
        ]
        if value.lower() not in supported_frameworks:
            raise serializers.ValidationError(
                f"Framework must be one of: {', '.join(supported_frameworks)}"
            )
        return value.lower()
    
    def validate_language(self, value):
        """Validate language choice"""
        supported_languages = [
            'javascript', 'typescript', 'python', 'java',
            'go', 'rust', 'php', 'ruby'
        ]
        if value.lower() not in supported_languages:
            raise serializers.ValidationError(
                f"Language must be one of: {', '.join(supported_languages)}"
            )
        return value.lower()


class CodeAnalysisRequestSerializer(serializers.Serializer):
    """Serializer for code analysis requests"""
    
    code = serializers.CharField()
    analysis_type = serializers.ChoiceField(choices=[
        ('review', 'Code Review'),
        ('optimize', 'Optimization Suggestions'),
        ('debug', 'Bug Detection'),
        ('explain', 'Code Explanation'),
        ('test', 'Generate Tests'),
        ('document', 'Generate Documentation'),
    ])
    language = serializers.CharField(max_length=50, required=False)
    context = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    
    def validate_code(self, value):
        """Validate code input"""
        if len(value) > 50000:  # 50KB limit
            raise serializers.ValidationError("Code input too large (max 50KB)")
        return value 