"""
AI Engine models for the Lovable.dev clone.
"""

from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
import json

from apps.common.models import TimestampedModel, UUIDModel
from apps.projects.models import Project


class AIProvider(TimestampedModel, UUIDModel):
    """
    Configuration for different AI providers (OpenAI, Anthropic, etc.)
    """
    
    PROVIDER_CHOICES = [
        ('openai', 'OpenAI'),
        ('anthropic', 'Anthropic (Claude)'),
        ('google', 'Google (Gemini)'),
        ('ollama', 'Ollama (Local)'),
        ('local', 'Local Model'),
        ('custom', 'Custom API'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('maintenance', 'Maintenance'),
    ]
    
    name = models.CharField(max_length=100)
    provider_type = models.CharField(max_length=20, choices=PROVIDER_CHOICES)
    api_endpoint = models.URLField(blank=True)
    api_key_required = models.BooleanField(default=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='active')
    
    # Configuration
    max_tokens = models.PositiveIntegerField(default=4000)
    supports_streaming = models.BooleanField(default=True)
    supports_function_calling = models.BooleanField(default=False)
    rate_limit_per_minute = models.PositiveIntegerField(default=60)
    
    # Metadata
    description = models.TextField(blank=True)
    pricing_info = models.JSONField(default=dict, blank=True)
    
    class Meta:
        db_table = 'ai_providers'
        verbose_name = _('AI Provider')
        verbose_name_plural = _('AI Providers')
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.get_provider_type_display()})"


class AIModel(TimestampedModel, UUIDModel):
    """
    Specific AI models available from providers
    """
    
    CAPABILITY_CHOICES = [
        ('code_generation', 'Code Generation'),
        ('code_review', 'Code Review'),
        ('explanation', 'Code Explanation'),
        ('debugging', 'Debugging'),
        ('optimization', 'Code Optimization'),
        ('testing', 'Test Generation'),
        ('documentation', 'Documentation'),
        ('general', 'General Purpose'),
    ]
    
    provider = models.ForeignKey(AIProvider, on_delete=models.CASCADE, related_name='models')
    name = models.CharField(max_length=100)
    model_id = models.CharField(max_length=100)  # e.g., "gpt-4", "claude-3-sonnet"
    
    # Capabilities
    capabilities = models.JSONField(default=list)  # List of CAPABILITY_CHOICES
    max_context_length = models.PositiveIntegerField(default=8000)
    max_output_tokens = models.PositiveIntegerField(default=2000)
    
    # Performance
    is_default = models.BooleanField(default=False)
    is_available = models.BooleanField(default=True)
    quality_score = models.DecimalField(max_digits=3, decimal_places=2, default=0.85)  # 0-1 scale
    speed_score = models.DecimalField(max_digits=3, decimal_places=2, default=0.75)    # 0-1 scale
    
    # Pricing
    cost_per_input_token = models.DecimalField(max_digits=10, decimal_places=8, default=0.0)
    cost_per_output_token = models.DecimalField(max_digits=10, decimal_places=8, default=0.0)
    
    class Meta:
        db_table = 'ai_models'
        verbose_name = _('AI Model')
        verbose_name_plural = _('AI Models')
        ordering = ['-is_default', '-quality_score']
        unique_together = ['provider', 'model_id']
    
    def __str__(self):
        return f"{self.provider.name} - {self.name}"


class PromptTemplate(TimestampedModel, UUIDModel):
    """
    Reusable prompt templates for different coding tasks
    """
    
    TEMPLATE_TYPES = [
        ('project_generation', 'Full Project Generation'),
        ('component_generation', 'Component Generation'),
        ('function_generation', 'Function Generation'),
        ('code_review', 'Code Review'),
        ('bug_fix', 'Bug Fix'),
        ('optimization', 'Code Optimization'),
        ('testing', 'Test Generation'),
        ('documentation', 'Documentation'),
        ('refactoring', 'Code Refactoring'),
        ('custom', 'Custom Template'),
    ]
    
    name = models.CharField(max_length=200)
    template_type = models.CharField(max_length=30, choices=TEMPLATE_TYPES)
    description = models.TextField()
    
    # Template content
    system_prompt = models.TextField(help_text="System message to set AI behavior")
    user_prompt_template = models.TextField(help_text="Template with placeholders like {description}, {framework}")
    
    # Metadata
    variables = models.JSONField(default=list, help_text="List of variable names used in template")
    frameworks = models.JSONField(default=list, blank=True, help_text="Supported frameworks")
    languages = models.JSONField(default=list, blank=True, help_text="Supported programming languages")
    
    # Usage stats
    use_count = models.PositiveIntegerField(default=0)
    success_rate = models.DecimalField(max_digits=5, decimal_places=4, default=0.0)
    
    # Visibility
    is_public = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_prompts')
    
    class Meta:
        db_table = 'prompt_templates'
        verbose_name = _('Prompt Template')
        verbose_name_plural = _('Prompt Templates')
        ordering = ['-is_featured', '-use_count']
        indexes = [
            models.Index(fields=['template_type', 'is_public']),
            models.Index(fields=['is_featured', 'use_count']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_template_type_display()})"


class AIConversation(TimestampedModel, UUIDModel):
    """
    AI conversation sessions for code generation
    """
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='ai_conversations')
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='ai_conversations', null=True, blank=True)
    
    title = models.CharField(max_length=200)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='active')
    
    # AI Configuration
    ai_model = models.ForeignKey(AIModel, on_delete=models.SET_NULL, null=True)
    prompt_template = models.ForeignKey(PromptTemplate, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Context
    initial_prompt = models.TextField()
    context_data = models.JSONField(default=dict, blank=True)  # Framework, language, requirements, etc.
    
    # Results
    total_messages = models.PositiveIntegerField(default=0)
    total_tokens_used = models.PositiveIntegerField(default=0)
    total_cost = models.DecimalField(max_digits=10, decimal_places=6, default=0.0)
    
    # Metadata
    session_metadata = models.JSONField(default=dict, blank=True)
    
    class Meta:
        db_table = 'ai_conversations'
        verbose_name = _('AI Conversation')
        verbose_name_plural = _('AI Conversations')
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['project', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.user.username}"


class AIMessage(TimestampedModel, UUIDModel):
    """
    Individual messages within an AI conversation
    """
    
    ROLE_CHOICES = [
        ('system', 'System'),
        ('user', 'User'),
        ('assistant', 'Assistant'),
        ('function', 'Function'),
    ]
    
    conversation = models.ForeignKey(AIConversation, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    content = models.TextField()
    
    # Metadata
    tokens_used = models.PositiveIntegerField(default=0)
    processing_time = models.DecimalField(max_digits=8, decimal_places=3, default=0.0)  # seconds
    function_call = models.JSONField(null=True, blank=True)
    
    # References
    parent_message = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True)
    
    class Meta:
        db_table = 'ai_messages'
        verbose_name = _('AI Message')
        verbose_name_plural = _('AI Messages')
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['conversation', 'created_at']),
            models.Index(fields=['role', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.get_role_display()}: {self.content[:50]}..."


class CodeGenerationRequest(TimestampedModel, UUIDModel):
    """
    Specific code generation requests and their results
    """
    
    REQUEST_TYPES = [
        ('full_project', 'Full Project'),
        ('component', 'Component'),
        ('function', 'Function'),
        ('class', 'Class'),
        ('module', 'Module'),
        ('test', 'Test File'),
        ('config', 'Configuration'),
        ('documentation', 'Documentation'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    
    conversation = models.ForeignKey(AIConversation, on_delete=models.CASCADE, related_name='generation_requests')
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='generation_requests')
    
    request_type = models.CharField(max_length=20, choices=REQUEST_TYPES)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')
    
    # Request details
    description = models.TextField()
    target_path = models.CharField(max_length=500, blank=True)  # Where to save generated code
    framework = models.CharField(max_length=100, blank=True)
    language = models.CharField(max_length=50, blank=True)
    
    # Generation parameters
    generation_params = models.JSONField(default=dict, blank=True)
    
    # Results
    generated_code = models.TextField(blank=True)
    generated_files = models.JSONField(default=list, blank=True)  # List of file paths created
    error_message = models.TextField(blank=True)
    
    # Metrics
    processing_time = models.DecimalField(max_digits=8, decimal_places=3, default=0.0)
    tokens_used = models.PositiveIntegerField(default=0)
    cost = models.DecimalField(max_digits=10, decimal_places=6, default=0.0)
    
    class Meta:
        db_table = 'code_generation_requests'
        verbose_name = _('Code Generation Request')
        verbose_name_plural = _('Code Generation Requests')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['project', 'status']),
            models.Index(fields=['conversation', 'created_at']),
            models.Index(fields=['status', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.get_request_type_display()} for {self.project.name}"


class UserAISettings(TimestampedModel, UUIDModel):
    """
    User-specific AI preferences and API keys
    """
    
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='ai_settings')
    
    # API Keys (encrypted)
    openai_api_key = models.CharField(max_length=255, blank=True)
    anthropic_api_key = models.CharField(max_length=255, blank=True)
    google_api_key = models.CharField(max_length=255, blank=True)
    
    # Preferences
    default_ai_model = models.ForeignKey(AIModel, on_delete=models.SET_NULL, null=True, blank=True)
    preferred_framework = models.CharField(max_length=100, blank=True)
    preferred_language = models.CharField(max_length=50, blank=True)
    
    # Usage limits
    daily_token_limit = models.PositiveIntegerField(default=100000)
    monthly_spend_limit = models.DecimalField(max_digits=10, decimal_places=2, default=50.0)
    
    # Usage tracking
    tokens_used_today = models.PositiveIntegerField(default=0)
    tokens_used_month = models.PositiveIntegerField(default=0)
    spend_this_month = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    last_reset_date = models.DateField(auto_now_add=True)
    
    # Features
    enable_code_review = models.BooleanField(default=True)
    enable_auto_suggestions = models.BooleanField(default=True)
    enable_cost_warnings = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'user_ai_settings'
        verbose_name = _('User AI Settings')
        verbose_name_plural = _('User AI Settings')
    
    def __str__(self):
        return f"AI Settings for {self.user.username}" 