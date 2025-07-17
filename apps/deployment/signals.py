"""
Signals for deployment app.
"""

from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.utils import timezone
from .models import Deployment, Environment, MonitoringAlert


@receiver(post_save, sender=Deployment)
def deployment_status_changed(sender, instance, created, **kwargs):
    """Handle deployment status changes."""
    if not created:
        # Check if status changed
        original = Deployment.objects.get(pk=instance.pk)
        if original and original.status != instance.status:
            # Log status change
            from .models import DeploymentLog
            DeploymentLog.objects.create(
                deployment=instance,
                level='info',
                message=f'Deployment status changed to {instance.get_status_display()}',
                step='status_change',
                metadata={'previous_status': original.status, 'new_status': instance.status}
            )


@receiver(post_save, sender=Environment)
def environment_created(sender, instance, created, **kwargs):
    """Handle environment creation."""
    if created:
        from .services import WebhookService
        
        # Trigger webhook for environment creation
        WebhookService.trigger_webhooks(
            instance.project,
            'environment_created',
            {
                'environment_id': str(instance.id),
                'environment_name': instance.name,
                'environment_type': instance.environment_type,
            }
        )


@receiver(post_save, sender=MonitoringAlert)
def alert_created(sender, instance, created, **kwargs):
    """Handle alert creation."""
    if created:
        from .services import WebhookService
        
        # Trigger webhook for alert
        WebhookService.trigger_webhooks(
            instance.environment.project,
            'alert_triggered',
            {
                'alert_id': str(instance.id),
                'alert_type': instance.alert_type,
                'severity': instance.severity,
                'title': instance.title,
                'environment': instance.environment.name,
            }
        ) 