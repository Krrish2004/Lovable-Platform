"""
Common App Configuration

This app contains shared utilities, base models, and common functionality
used across the Lovable.dev Clone application.
"""

from django.apps import AppConfig


class CommonConfig(AppConfig):
    """Configuration for the Common app."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.common'
    verbose_name = 'Common Utilities'
    
    def ready(self):
        """Initialize the app when Django starts."""
        # Import signals here if needed
        pass 