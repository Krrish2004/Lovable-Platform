"""
Custom permissions for projects app.
"""

from rest_framework import permissions


class IsProjectOwner(permissions.BasePermission):
    """Permission that only allows project owners to access the resource."""
    
    def has_object_permission(self, request, view, obj):
        # Get the project object
        if hasattr(obj, 'owner'):
            project = obj
        elif hasattr(obj, 'project'):
            project = obj.project
        else:
            return False
        
        return project.owner == request.user


class IsProjectOwnerOrCollaborator(permissions.BasePermission):
    """Permission that allows project owners and collaborators to access the resource."""
    
    def has_object_permission(self, request, view, obj):
        # Get the project object
        if hasattr(obj, 'owner'):
            project = obj
        elif hasattr(obj, 'project'):
            project = obj.project
        else:
            return False
        
        # Check if user is the owner
        if project.owner == request.user:
            return True
        
        # Check if user is a collaborator
        return project.collaborators.filter(user=request.user).exists() 