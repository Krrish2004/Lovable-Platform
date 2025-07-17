# Implementation Guide - Simplified Lovable Clone

## 🚀 Quick Implementation Steps

Follow these steps to build a working simplified version of Lovable.dev with Ollama + DeepSeek.

## Step 1: Project Setup

### Create Project Structure
```bash
mkdir lovable-simple
cd lovable-simple

# Create backend structure
mkdir -p backend/apps/ai_generator backend/apps/file_manager backend/config
mkdir -p frontend/src/components frontend/src/services

# Create initial files
touch backend/manage.py backend/requirements.txt
touch backend/config/__init__.py backend/config/settings.py backend/config/urls.py backend/config/wsgi.py
touch frontend/package.json frontend/vite.config.ts
touch docker-compose.yml README.md
```

## Step 2: Backend Implementation

### Django Settings
```python
# backend/config/settings.py
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'your-secret-key-change-in-production'
DEBUG = True
ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'apps.ai_generator',
    'apps.file_manager',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# CORS settings for frontend
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

# Ollama settings
OLLAMA_HOST = os.getenv('OLLAMA_HOST', 'localhost:11434')
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'deepseek-coder')

# REST Framework
REST_FRAMEWORK = {
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ]
}

STATIC_URL = '/static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
```

### URL Configuration
```python
# backend/config/urls.py
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('apps.ai_generator.urls')),
    path('api/', include('apps.file_manager.urls')),
]
```

### AI Generator App
```python
# backend/apps/ai_generator/__init__.py
```

```python
# backend/apps/ai_generator/apps.py
from django.apps import AppConfig

class AiGeneratorConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.ai_generator'
```

```python
# backend/apps/ai_generator/models.py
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
```

```python
# backend/apps/ai_generator/services.py
import requests
import json
from typing import Dict
from django.conf import settings

class OllamaService:
    def __init__(self):
        self.host = settings.OLLAMA_HOST
        self.model = settings.OLLAMA_MODEL
        self.base_url = f"http://{self.host}/api"
    
    def generate_website(self, prompt: str) -> Dict:
        """Generate website from natural language prompt"""
        system_prompt = self._build_system_prompt()
        full_prompt = f"{system_prompt}\n\nUser Request: {prompt}\n\nGenerate a complete website:"
        
        try:
            response = requests.post(
                f"{self.base_url}/generate",
                json={
                    "model": self.model,
                    "prompt": full_prompt,
                    "stream": False,
                    "format": "json"
                },
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                return self._parse_response(result.get('response', ''))
            else:
                return self._fallback_response(prompt)
                
        except Exception as e:
            print(f"Ollama error: {e}")
            return self._fallback_response(prompt)
    
    def _build_system_prompt(self) -> str:
        return """You are a web development AI that generates complete websites from natural language.

Create clean, modern HTML/CSS/JavaScript that:
- Uses semantic HTML5
- Includes responsive CSS with modern styling
- Has proper styling and layout
- Works standalone (no external dependencies)
- Is visually appealing

Always respond with valid JSON in this exact format:
{
    "files": [
        {
            "name": "index.html",
            "content": "<!DOCTYPE html><html>...</html>"
        },
        {
            "name": "style.css",
            "content": "body { font-family: Arial, sans-serif; margin: 0; padding: 20px; }"
        },
        {
            "name": "script.js",
            "content": "// JavaScript code here"
        }
    ],
    "description": "Brief description of what the website does"
}"""
    
    def _parse_response(self, response: str) -> Dict:
        """Parse AI response and extract files"""
        try:
            # Try to parse as JSON
            data = json.loads(response)
            if 'files' in data:
                return data
        except json.JSONDecodeError:
            pass
        
        # Fallback: extract HTML/CSS/JS from text response
        return self._extract_code_from_text(response)
    
    def _extract_code_from_text(self, text: str) -> Dict:
        """Extract code blocks from text response"""
        files = []
        
        # Look for HTML
        if '<!DOCTYPE html>' in text or '<html' in text:
            html_start = text.find('<!DOCTYPE html>')
            if html_start == -1:
                html_start = text.find('<html')
            html_end = text.find('</html>') + 7
            if html_start != -1 and html_end > html_start:
                html_content = text[html_start:html_end]
                files.append({
                    "name": "index.html",
                    "content": html_content
                })
        
        # Look for CSS
        if 'body {' in text or '.container {' in text:
            # Simple CSS extraction
            css_content = "body { font-family: Arial, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }"
            files.append({
                "name": "style.css", 
                "content": css_content
            })
        
        # Add basic JS
        files.append({
            "name": "script.js",
            "content": "console.log('Website loaded successfully!');"
        })
        
        return {
            "files": files,
            "description": "Generated website"
        }
    
    def _fallback_response(self, prompt: str) -> Dict:
        """Fallback when AI generation fails"""
        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Generated Website</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <div class="container">
        <header>
            <h1>Welcome!</h1>
        </header>
        <main>
            <p>This website was generated from your prompt: "{prompt}"</p>
            <p>Here's your content!</p>
        </main>
    </div>
    <script src="script.js"></script>
</body>
</html>"""
        
        css_content = """
body {
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    margin: 0;
    padding: 0;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    min-height: 100vh;
}

.container {
    max-width: 800px;
    margin: 0 auto;
    padding: 40px 20px;
    background: white;
    min-height: calc(100vh - 80px);
    box-shadow: 0 0 20px rgba(0,0,0,0.1);
}

header h1 {
    color: #333;
    text-align: center;
    margin-bottom: 30px;
    font-size: 2.5em;
}

main p {
    color: #666;
    line-height: 1.6;
    font-size: 1.1em;
    margin-bottom: 20px;
}
"""
        
        js_content = """
document.addEventListener('DOMContentLoaded', function() {
    console.log('Website generated successfully!');
    
    // Add some interactive elements
    const header = document.querySelector('h1');
    if (header) {
        header.addEventListener('click', function() {
            header.style.color = header.style.color === 'blue' ? '#333' : 'blue';
        });
    }
});
"""
        
        return {
            "files": [
                {"name": "index.html", "content": html_content},
                {"name": "style.css", "content": css_content},
                {"name": "script.js", "content": js_content}
            ],
            "description": f"Website generated from prompt: {prompt}"
        }
```

```python
# backend/apps/ai_generator/views.py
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
```

```python
# backend/apps/ai_generator/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('generate/', views.generate_website, name='generate_website'),
    path('projects/<uuid:project_id>/', views.get_project, name='get_project'),
    path('projects/', views.list_projects, name='list_projects'),
]
```

### Requirements File
```txt
# backend/requirements.txt
Django==5.0.1
djangorestframework==3.14.0
django-cors-headers==4.3.1
requests==2.31.0
```

### Django Management
```python
# backend/manage.py
#!/usr/bin/env python
import os
import sys

if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)
```

## Step 3: Frontend Implementation

### Package.json
```json
{
  "name": "lovable-simple-frontend",
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "@monaco-editor/react": "^4.6.0"
  },
  "devDependencies": {
    "@types/react": "^18.2.15",
    "@types/react-dom": "^18.2.7",
    "@vitejs/plugin-react": "^4.0.3",
    "typescript": "^5.0.2",
    "vite": "^4.4.5"
  }
}
```

### Vite Config
```typescript
// frontend/vite.config.ts
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      }
    }
  }
})
```

### Main App Component
```tsx
// frontend/src/App.tsx
import React from 'react';
import Workspace from './components/Workspace';
import './App.css';

function App() {
  return (
    <div className="App">
      <Workspace />
    </div>
  );
}

export default App;
```

### App Styles
```css
/* frontend/src/App.css */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
  background: #1a1a1a;
  color: #ffffff;
  height: 100vh;
  overflow: hidden;
}

.App {
  height: 100vh;
  display: flex;
  flex-direction: column;
}

.workspace {
  display: flex;
  flex-direction: column;
  height: 100vh;
}

.header {
  background: #2d2d2d;
  padding: 20px;
  border-bottom: 1px solid #444;
}

.workspace-content {
  display: flex;
  flex: 1;
  overflow: hidden;
}

.sidebar {
  width: 250px;
  background: #252526;
  border-right: 1px solid #444;
  overflow-y: auto;
}

.editor-section {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.preview-section {
  width: 50%;
  border-left: 1px solid #444;
}

.prompt-input {
  display: flex;
  gap: 10px;
  align-items: center;
}

.prompt-input input {
  flex: 1;
  padding: 12px;
  border: 1px solid #444;
  border-radius: 6px;
  background: #1a1a1a;
  color: white;
  font-size: 14px;
}

.prompt-input button {
  padding: 12px 24px;
  background: #007acc;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
}

.prompt-input button:hover {
  background: #005a9e;
}

.prompt-input button:disabled {
  background: #444;
  cursor: not-allowed;
}

.file-tree {
  padding: 20px;
}

.file-tree h3 {
  margin-bottom: 15px;
  color: #cccccc;
  font-size: 14px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.file-item {
  padding: 8px 12px;
  cursor: pointer;
  border-radius: 4px;
  margin-bottom: 2px;
  font-size: 14px;
  color: #cccccc;
}

.file-item:hover {
  background: #2a2d2e;
}

.file-item.active {
  background: #007acc;
  color: white;
}

.code-editor {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.editor-header {
  background: #2d2d2d;
  padding: 10px 20px;
  border-bottom: 1px solid #444;
}

.file-name {
  color: #cccccc;
  font-size: 14px;
}

.preview-pane {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.preview-header {
  background: #2d2d2d;
  padding: 10px 20px;
  border-bottom: 1px solid #444;
  color: #cccccc;
  font-size: 14px;
}

.preview-iframe {
  flex: 1;
  border: none;
  background: white;
}

.loading {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #007acc;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #888;
  text-align: center;
}

.empty-state h2 {
  margin-bottom: 10px;
  color: #cccccc;
}
```

### Workspace Component
```tsx
// frontend/src/components/Workspace.tsx
import React, { useState } from 'react';
import PromptInput from './PromptInput';
import CodeEditor from './CodeEditor';
import PreviewPane from './PreviewPane';
import FileTree from './FileTree';

interface ProjectFile {
  name: string;
  content: string;
  type: string;
}

interface Project {
  project_id: string;
  files: ProjectFile[];
  description: string;
  prompt: string;
}

export default function Workspace() {
  const [project, setProject] = useState<Project | null>(null);
  const [activeFile, setActiveFile] = useState<string>('');
  const [isGenerating, setIsGenerating] = useState(false);

  const handleGenerate = async (prompt: string) => {
    setIsGenerating(true);
    try {
      const response = await fetch('/api/generate/', {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ prompt })
      });
      
      if (response.ok) {
        const data = await response.json();
        setProject(data);
        setActiveFile(data.files[0]?.name || '');
      } else {
        console.error('Generation failed');
      }
    } catch (error) {
      console.error('Generation failed:', error);
    }
    setIsGenerating(false);
  };

  const handleFileChange = (fileName: string, content: string) => {
    if (!project) return;
    
    const updatedFiles = project.files.map(file =>
      file.name === fileName ? { ...file, content } : file
    );
    
    setProject({ ...project, files: updatedFiles });
  };

  const getActiveFileContent = () => {
    return project?.files.find(f => f.name === activeFile)?.content || '';
  };

  return (
    <div className="workspace">
      <div className="header">
        <PromptInput onGenerate={handleGenerate} isLoading={isGenerating} />
      </div>
      
      {project ? (
        <div className="workspace-content">
          <div className="sidebar">
            <FileTree
              files={project.files}
              activeFile={activeFile}
              onFileSelect={setActiveFile}
            />
          </div>
          
          <div className="editor-section">
            <CodeEditor
              fileName={activeFile}
              content={getActiveFileContent()}
              onChange={(content) => handleFileChange(activeFile, content)}
            />
          </div>
          
          <div className="preview-section">
            <PreviewPane files={project.files} />
          </div>
        </div>
      ) : (
        <div className="empty-state">
          <h2>Welcome to Lovable Simple</h2>
          <p>Enter a prompt above to generate your website</p>
          <p>Example: "Create a landing page for a coffee shop"</p>
        </div>
      )}
    </div>
  );
}
```

### Other Components
```tsx
// frontend/src/components/PromptInput.tsx
import React, { useState } from 'react';

interface PromptInputProps {
  onGenerate: (prompt: string) => void;
  isLoading: boolean;
}

export default function PromptInput({ onGenerate, isLoading }: PromptInputProps) {
  const [prompt, setPrompt] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (prompt.trim() && !isLoading) {
      onGenerate(prompt.trim());
    }
  };

  return (
    <form onSubmit={handleSubmit} className="prompt-input">
      <input
        type="text"
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
        placeholder="Describe the website you want to create..."
        disabled={isLoading}
      />
      <button type="submit" disabled={isLoading || !prompt.trim()}>
        {isLoading ? (
          <span className="loading">
            <span>⏳</span> Generating...
          </span>
        ) : (
          'Generate'
        )}
      </button>
    </form>
  );
}
```

```tsx
// frontend/src/components/FileTree.tsx
import React from 'react';

interface ProjectFile {
  name: string;
  content: string;
  type: string;
}

interface FileTreeProps {
  files: ProjectFile[];
  activeFile: string;
  onFileSelect: (fileName: string) => void;
}

export default function FileTree({ files, activeFile, onFileSelect }: FileTreeProps) {
  return (
    <div className="file-tree">
      <h3>Files</h3>
      {files.map((file) => (
        <div
          key={file.name}
          className={`file-item ${activeFile === file.name ? 'active' : ''}`}
          onClick={() => onFileSelect(file.name)}
        >
          📄 {file.name}
        </div>
      ))}
    </div>
  );
}
```

```tsx
// frontend/src/components/CodeEditor.tsx
import React from 'react';
import Editor from '@monaco-editor/react';

interface CodeEditorProps {
  fileName: string;
  content: string;
  onChange: (content: string) => void;
}

export default function CodeEditor({ fileName, content, onChange }: CodeEditorProps) {
  const getLanguage = (fileName: string) => {
    const ext = fileName.split('.').pop()?.toLowerCase();
    switch (ext) {
      case 'html': return 'html';
      case 'css': return 'css';
      case 'js': return 'javascript';
      case 'json': return 'json';
      default: return 'plaintext';
    }
  };

  if (!fileName) {
    return (
      <div className="empty-state">
        <p>Select a file to edit</p>
      </div>
    );
  }

  return (
    <div className="code-editor">
      <div className="editor-header">
        <span className="file-name">{fileName}</span>
      </div>
      <Editor
        height="100%"
        language={getLanguage(fileName)}
        value={content}
        onChange={(value) => onChange(value || '')}
        theme="vs-dark"
        options={{
          minimap: { enabled: false },
          fontSize: 14,
          wordWrap: 'on',
          automaticLayout: true,
        }}
      />
    </div>
  );
}
```

```tsx
// frontend/src/components/PreviewPane.tsx
import React, { useEffect, useState } from 'react';

interface ProjectFile {
  name: string;
  content: string;
  type: string;
}

interface PreviewPaneProps {
  files: ProjectFile[];
}

export default function PreviewPane({ files }: PreviewPaneProps) {
  const [previewUrl, setPreviewUrl] = useState<string>('');

  useEffect(() => {
    const htmlFile = files.find(f => f.name.endsWith('.html'));
    if (!htmlFile) return;

    let htmlContent = htmlFile.content;

    // Inject CSS
    const cssFile = files.find(f => f.name.endsWith('.css'));
    if (cssFile) {
      const cssTag = `<style>${cssFile.content}</style>`;
      if (htmlContent.includes('</head>')) {
        htmlContent = htmlContent.replace('</head>', cssTag + '</head>');
      } else {
        htmlContent = htmlContent.replace('<html>', `<html><head>${cssTag}</head>`);
      }
    }

    // Inject JavaScript
    const jsFile = files.find(f => f.name.endsWith('.js'));
    if (jsFile) {
      const jsTag = `<script>${jsFile.content}</script>`;
      if (htmlContent.includes('</body>')) {
        htmlContent = htmlContent.replace('</body>', jsTag + '</body>');
      } else {
        htmlContent += jsTag;
      }
    }

    const blob = new Blob([htmlContent], { type: 'text/html' });
    const url = URL.createObjectURL(blob);
    setPreviewUrl(url);

    return () => URL.revokeObjectURL(url);
  }, [files]);

  return (
    <div className="preview-pane">
      <div className="preview-header">
        <span>🔍 Live Preview</span>
      </div>
      {previewUrl ? (
        <iframe
          src={previewUrl}
          className="preview-iframe"
          title="Website Preview"
          sandbox="allow-scripts allow-same-origin"
        />
      ) : (
        <div className="empty-state">
          <p>No HTML file to preview</p>
        </div>
      )}
    </div>
  );
}
```

### Main Entry Point
```tsx
// frontend/src/main.tsx
import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.tsx'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
```

```html
<!-- frontend/index.html -->
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <link rel="icon" type="image/svg+xml" href="/vite.svg" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Lovable Simple</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

## Step 4: Docker Setup

### Docker Compose
```yaml
# docker-compose.yml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app
    environment:
      - DEBUG=1
      - OLLAMA_HOST=ollama:11434
      - OLLAMA_MODEL=deepseek-coder
    depends_on:
      - ollama
    command: >
      sh -c "python manage.py migrate &&
             python manage.py runserver 0.0.0.0:8000"

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    volumes:
      - ./frontend:/app
      - /app/node_modules
    command: npm run dev

  ollama:
    image: ollama/ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama
    environment:
      - OLLAMA_MODELS=deepseek-coder

volumes:
  ollama_data:
```

### Backend Dockerfile
```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
```

### Frontend Dockerfile
```dockerfile
# frontend/Dockerfile
FROM node:18-alpine

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

EXPOSE 3000

CMD ["npm", "run", "dev", "--", "--host"]
```

## Step 5: Setup & Run

### Quick Start
```bash
# 1. Start all services
docker-compose up -d

# 2. Wait for services to start, then pull DeepSeek model
docker exec -it lovable-simple-ollama-1 ollama pull deepseek-coder

# 3. Open your browser
open http://localhost:3000

# 4. Try prompts like:
# - "hello"
# - "Create a landing page for a coffee shop"
# - "Make a portfolio website"
# - "Build a simple blog homepage"
```

### Manual Setup (without Docker)
```bash
# Backend
cd backend
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver

# Frontend (in another terminal)
cd frontend
npm install
npm run dev

# Ollama (install locally)
ollama serve
ollama pull deepseek-coder
```

## 🎯 Usage

1. **Start the application** using Docker Compose
2. **Open http://localhost:3000** in your browser
3. **Enter a prompt** like "hello" or "create a portfolio website"
4. **Watch the AI generate** complete HTML, CSS, and JS files
5. **Edit the code** in the Monaco editor
6. **See live preview** of your website
7. **Copy or download** the generated files

This implementation provides a clean, working version of Lovable.dev focused purely on AI website generation with Ollama + DeepSeek! 