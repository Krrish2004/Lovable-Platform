"""
Common Models

Base models and utilities shared across the application.
"""

from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid


class TimestampedModel(models.Model):
    """Abstract base model with created and updated timestamps."""
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        abstract = True


class UUIDModel(models.Model):
    """Abstract base model with UUID primary key."""
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    class Meta:
        abstract = True


class BaseModel(UUIDModel, TimestampedModel):
    """
    Abstract base model combining UUID and timestamp functionality.
    
    This should be used as the base for most models in the application.
    """
    
    class Meta:
        abstract = True


class SoftDeleteModel(models.Model):
    """Abstract model for soft delete functionality."""
    
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        abstract = True
    
    def soft_delete(self):
        """Mark the object as deleted without actually deleting it."""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save()
    
    def restore(self):
        """Restore a soft-deleted object."""
        self.is_deleted = False
        self.deleted_at = None
        self.save()


class UserOwnedModel(models.Model):
    """Abstract model for objects owned by users."""
    
    owner = models.ForeignKey(
        get_user_model(),
        on_delete=models.CASCADE,
        related_name='%(class)s_owned'
    )
    
    class Meta:
        abstract = True 