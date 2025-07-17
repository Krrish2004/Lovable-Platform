"""
Management command to set up Ollama provider and model.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from apps.ai_engine.models import AIProvider, AIModel, UserAISettings

User = get_user_model()


class Command(BaseCommand):
    help = 'Set up Ollama provider and deepseek-r1 model'

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('Setting up Ollama provider and deepseek-r1 model...')
        )

        # Create Ollama provider
        ollama_provider, created = AIProvider.objects.get_or_create(
            provider_type='ollama',
            defaults={
                'name': 'Ollama Local',
                'api_endpoint': 'http://localhost:11434',
                'api_key_required': False,
                'status': 'active',
                'max_tokens': 8000,
                'supports_streaming': True,
                'supports_function_calling': False,
                'rate_limit_per_minute': 0,  # No rate limit for local
                'description': 'Local Ollama AI models',
                'pricing_info': {'cost': 'free', 'note': 'Local model - no API costs'}
            }
        )

        if created:
            self.stdout.write(
                self.style.SUCCESS(f'Created Ollama provider: {ollama_provider.name}')
            )
        else:
            self.stdout.write(
                self.style.WARNING(f'Ollama provider already exists: {ollama_provider.name}')
            )

        # Create deepseek-r1 model
        deepseek_model, created = AIModel.objects.get_or_create(
            provider=ollama_provider,
            model_id='deepseek-r1:14b',
            defaults={
                'name': 'DeepSeek R1 14B',
                'capabilities': ['code_generation', 'code_review', 'explanation', 'debugging', 'general'],
                'max_context_length': 16384,
                'max_output_tokens': 4096,
                'is_default': True,  # Set as default
                'is_available': True,
                'quality_score': 0.90,
                'speed_score': 0.85,
                'cost_per_input_token': 0.0,  # Free local model
                'cost_per_output_token': 0.0,  # Free local model
            }
        )

        if created:
            self.stdout.write(
                self.style.SUCCESS(f'Created DeepSeek R1 model: {deepseek_model.name}')
            )
        else:
            self.stdout.write(
                self.style.WARNING(f'DeepSeek R1 model already exists: {deepseek_model.name}')
            )

        # Set all other models as non-default
        AIModel.objects.exclude(id=deepseek_model.id).update(is_default=False)

        # Update all user settings to use Ollama as default
        updated_count = 0
        for user in User.objects.all():
            user_settings, created = UserAISettings.objects.get_or_create(
                user=user,
                defaults={
                    'default_ai_model': deepseek_model,
                    'preferred_framework': 'react',
                    'preferred_language': 'javascript',
                    'daily_token_limit': 1000000,  # Much higher for free local model
                    'monthly_spend_limit': 0.0,  # No cost
                    'enable_code_review': True,
                    'enable_auto_suggestions': True,
                    'enable_cost_warnings': False,  # No cost for local model
                }
            )
            
            if not created:
                # Update existing settings to use Ollama
                user_settings.default_ai_model = deepseek_model
                user_settings.enable_cost_warnings = False
                user_settings.daily_token_limit = 1000000
                user_settings.monthly_spend_limit = 0.0
                user_settings.save()
            
            updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Updated {updated_count} user settings to use DeepSeek R1 as default'
            )
        )

        # Test Ollama connection
        try:
            import requests
            response = requests.get('http://localhost:11434/api/tags', timeout=5)
            if response.status_code == 200:
                models_data = response.json()
                available_models = [model['name'] for model in models_data.get('models', [])]
                
                if 'deepseek-r1:14b' in available_models:
                    self.stdout.write(
                        self.style.SUCCESS('✅ Ollama is running and deepseek-r1:14b is available!')
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING(
                            f'⚠️  Ollama is running but deepseek-r1:14b not found. Available models: {available_models}'
                        )
                    )
            else:
                self.stdout.write(
                    self.style.ERROR(f'❌ Ollama API returned status {response.status_code}')
                )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Could not connect to Ollama: {e}')
            )
            self.stdout.write(
                self.style.WARNING('Make sure Ollama is running: ollama serve')
            )

        self.stdout.write(
            self.style.SUCCESS('\n🎉 Ollama setup complete! Your AI chat will now use DeepSeek R1 14B locally.')
        ) 