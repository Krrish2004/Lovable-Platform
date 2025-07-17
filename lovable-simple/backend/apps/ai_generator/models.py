from django.db import models
import uuid

class GeneratedProject(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    prompt = models.TextField()
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Project: {self.prompt[:50]}..."

class ProjectFile(models.Model):
    project = models.ForeignKey(GeneratedProject, on_delete=models.CASCADE, related_name='files')
    name = models.CharField(max_length=255)
    content = models.TextField()
    file_type = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.project.id}: {self.name}" 