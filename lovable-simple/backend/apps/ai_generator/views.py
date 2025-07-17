from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .services import OllamaService
from .models import GeneratedProject, ProjectFile

@api_view(['POST'])
def generate_website(request):
    """Generate website from natural language prompt"""
    prompt = request.data.get('prompt', '').strip()
    
    if not prompt:
        return Response({'error': 'Prompt is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    # Generate using Ollama
    ollama_service = OllamaService()
    result = ollama_service.generate_website(prompt)
    
    # Save to database
    project = GeneratedProject.objects.create(
        prompt=prompt,
        description=result.get('description', '')
    )
    
    # Save files
    for file_data in result.get('files', []):
        ProjectFile.objects.create(
            project=project,
            name=file_data['name'],
            content=file_data['content'],
            file_type=file_data['name'].split('.')[-1] if '.' in file_data['name'] else 'txt'
        )
    
    return Response({
        'project_id': str(project.id),
        'files': result.get('files', []),
        'description': result.get('description', ''),
        'prompt': prompt
    })

@api_view(['GET'])
def get_project(request, project_id):
    """Get project files"""
    try:
        project = GeneratedProject.objects.get(id=project_id)
        files = [
            {
                'name': f.name,
                'content': f.content,
                'type': f.file_type
            }
            for f in project.files.all()
        ]
        
        return Response({
            'project_id': str(project.id),
            'prompt': project.prompt,
            'description': project.description,
            'files': files
        })
    except GeneratedProject.DoesNotExist:
        return Response({'error': 'Project not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['GET'])
def list_projects(request):
    """List all generated projects"""
    projects = GeneratedProject.objects.all().order_by('-created_at')[:20]
    
    project_list = [
        {
            'id': str(p.id),
            'prompt': p.prompt,
            'description': p.description,
            'created_at': p.created_at,
            'file_count': p.files.count()
        }
        for p in projects
    ]
    
    return Response({'projects': project_list}) 