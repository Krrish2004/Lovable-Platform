"""
Signals for collaboration app.
"""

from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.utils import timezone
from .models import SessionParticipant, DocumentLock, CollaborationEvent


@receiver(post_save, sender=SessionParticipant)
def participant_joined(sender, instance, created, **kwargs):
    """Create event when participant joins session."""
    if created:
        CollaborationEvent.objects.create(
            session=instance.session,
            user=instance.user,
            event_type='join',
            data={
                'participant_id': str(instance.id),
                'display_name': instance.display_name,
                'cursor_color': instance.cursor_color,
            }
        )


@receiver(post_delete, sender=SessionParticipant)
def participant_left(sender, instance, **kwargs):
    """Create event when participant leaves session."""
    CollaborationEvent.objects.create(
        session=instance.session,
        user=instance.user,
        event_type='leave',
        data={
            'participant_id': str(instance.id),
            'left_at': timezone.now().isoformat(),
        }
    )


@receiver(post_save, sender=DocumentLock)
def lock_acquired(sender, instance, created, **kwargs):
    """Create event when document lock is acquired."""
    if created:
        CollaborationEvent.objects.create(
            session=instance.session,
            user=instance.user,
            event_type='lock_acquire',
            file=instance.file,
            data={
                'lock_id': str(instance.id),
                'lock_type': instance.lock_type,
                'file_id': str(instance.file.id),
                'file_name': instance.file.name,
            }
        )


@receiver(post_delete, sender=DocumentLock)
def lock_released(sender, instance, **kwargs):
    """Create event when document lock is released."""
    CollaborationEvent.objects.create(
        session=instance.session,
        user=instance.user,
        event_type='lock_release',
        file=instance.file,
        data={
            'lock_id': str(instance.id),
            'lock_type': instance.lock_type,
            'file_id': str(instance.file.id),
            'file_name': instance.file.name,
        }
    ) 