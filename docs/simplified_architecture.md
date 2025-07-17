# Simplified Lovable.dev Clone - Core Architecture

## 🎯 Project Overview

A simplified version of Lovable.dev that focuses purely on **natural language to website generation** using **Ollama + DeepSeek**, with a clean workspace interface for code preview and editing.

### Core Philosophy
- **Simplicity First**: Remove all enterprise features, focus on core AI generation
- **Local AI**: Use Ollama + DeepSeek for offline/local AI capabilities  
- **Instant Preview**: Real-time code preview and editing
- **Zero Setup**: No authentication, no user management, just start generating

### What We're Building
When a user types "hello" → AI generates a complete website with a hello page → User can preview and edit the code → Download or save locally.

## 🏗️ Simplified System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (React + TypeScript)            │
│  ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐│
│  │  Prompt Input   │ │   Code Editor   │ │  Live Preview   ││
│  │                 │ │   (Monaco)      │ │                 ││
│  └─────────────────┘ └─────────────────┘ └─────────────────┘│
└─────────────────────────────────────────────────────────────┘
                                │
                        REST API (Django)
                                │
┌─────────────────────────────────────────────────────────────┐
│                      Backend Services                       │
│  ┌─────────────────┐ ┌─────────────────┐                   │
│  │  AI Generator   │ │ File Manager    │                   │
│  │ (Ollama/DeepSeek│ │                 │                   │
│  └─────────────────┘ └─────────────────┘                   │
└─────────────────────────────────────────────────────────────┘
                                │
┌─────────────────────────────────────────────────────────────┐
│                    Storage & Services                       │
│  ┌─────────────────┐ ┌─────────────────┐                   │
│  │     Ollama      │ │  Local Storage  │                   │
│  │   DeepSeek LLM  │ │   (SQLite)      │                   │
│  └─────────────────┘ └─────────────────┘                   │
└─────────────────────────────────────────────────────────────┘
```

## 📱 Core Components

### 1. AI Generation Service (Django)
**Purpose**: Generate websites from natural language using Ollama + DeepSeek
**Tech Stack**: Django, Ollama Python SDK, SQLite
**Features**:
- Natural language processing
- HTML/CSS/JS generation
- Component-based generation
- Template system

### 2. File Management Service (Django)
**Purpose**: Simple file operations and project structure
**Tech Stack**: Django, Local File System
**Features**:
- Create/Read/Update/Delete files
- Project structure management
- Export functionality
- Basic versioning

### 3. Frontend Workspace (React)
**Purpose**: Clean UI for input, editing, and preview
**Tech Stack**: React, TypeScript, Monaco Editor, Vite
**Features**:
- Prompt input interface
- Code editor (Monaco)
- Live preview iframe
- File tree navigation
- Export/download options

## 🗂️ Simplified Project Structure

```
lovable-simple/
├── backend/                    # Django backend
│   ├── config/
│   │   ├── settings.py        # Simple settings
│   │   ├── urls.py           
│   │   └── wsgi.py           
│   ├── apps/
│   │   ├── ai_generator/     # AI generation logic
│   │   │   ├── models.py     # Simple models
│   │   │   ├── views.py      # API endpoints
│   │   │   ├── services.py   # Ollama integration
│   │   │   └── prompts.py    # Prompt templates
│   │   └── file_manager/     # File operations
│   │       ├── models.py     
│   │       ├── views.py      
│   │       └── services.py   
│   ├── requirements.txt      
│   └── manage.py            
├── frontend/                   # React frontend
│   ├── src/
│   │   ├── components/
│   │   │   ├── PromptInput.tsx
│   │   │   ├── CodeEditor.tsx
│   │   │   ├── PreviewPane.tsx
│   │   │   ├── FileTree.tsx
│   │   │   └── Workspace.tsx
│   │   ├── services/
│   │   │   └── api.ts        # Backend API calls
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── docker-compose.yml          # Development setup
└── README.md
```

## 🤖 AI Integration with Ollama + DeepSeek

### Ollama Setup
```python
# apps/ai_generator/services.py
import ollama
from typing import Dict, List
import json

class OllamaService:
    def __init__(self):
        self.model = "deepseek-coder"  # Or deepseek-chat
        
    def generate_website(self, prompt: str) -> Dict:
        """Generate complete website from natural language prompt"""
        system_prompt = self._build_system_prompt()
        
        response = ollama.generate(
            model=self.model,
            prompt=f"{system_prompt}\n\nUser Request: {prompt}",
            format="json"
        )
        
        return self._parse_response(response['response'])
    
    def _build_system_prompt(self) -> str:
        return """
        You are a web development AI that generates complete websites from natural language.
        
        Generate clean, modern HTML/CSS/JavaScript that:
        - Uses semantic HTML5
        - Includes responsive CSS
        - Has proper styling
        - Works standalone (no external dependencies)
        
        Response format:
        {
            "files": [
                {
                    "name": "index.html",
                    "content": "<!DOCTYPE html>..."
                },
                {
                    "name": "style.css", 
                    "content": "body { ... }"
                },
                {
                    "name": "script.js",
                    "content": "// JavaScript code"
                }
            ],
            "description": "What the website does"
        }
        """
    
    def _parse_response(self, response: str) -> Dict:
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            # Fallback for non-JSON responses
            return {
                "files": [
                    {
                        "name": "index.html",
                        "content": f"<html><body><h1>Generated Content</h1><p>{response}</p></body></html>"
                    }
                ],
                "description": "Simple webpage"
            }
```

### Django Models (Minimal)
```python
# apps/ai_generator/models.py
from django.db import models
import uuid

class GeneratedProject(models.Model):
    """Simple project tracking"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    prompt = models.TextField()
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class ProjectFile(models.Model):
    """Generated files"""
    project = models.ForeignKey(GeneratedProject, on_delete=models.CASCADE, related_name='files')
    name = models.CharField(max_length=255)
    content = models.TextField()
    file_type = models.CharField(max_length=20)  # html, css, js
    created_at = models.DateTimeField(auto_now_add=True)
```

### API Endpoints (Minimal)
```python
# apps/ai_generator/views.py
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .services import OllamaService
from .models import GeneratedProject, ProjectFile

@api_view(['POST'])
def generate_website(request):
    """Generate website from natural language prompt"""
    prompt = request.data.get('prompt', '')
    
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
            file_type=file_data['name'].split('.')[-1]
        )
    
    return Response({
        'project_id': project.id,
        'files': result.get('files', []),
        'description': result.get('description', '')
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
            'project_id': project.id,
            'prompt': project.prompt,
            'description': project.description,
            'files': files
        })
    except GeneratedProject.DoesNotExist:
        return Response({'error': 'Project not found'}, status=status.HTTP_404_NOT_FOUND)
```

## 🎨 Frontend Workspace Design

### Main Workspace Component
```tsx
// src/components/Workspace.tsx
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
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt })
      });
      
      const data = await response.json();
      setProject(data);
      setActiveFile(data.files[0]?.name || '');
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

  return (
    <div className="workspace">
      <div className="header">
        <PromptInput onGenerate={handleGenerate} isLoading={isGenerating} />
      </div>
      
      {project && (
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
              content={project.files.find(f => f.name === activeFile)?.content || ''}
              onChange={(content) => handleFileChange(activeFile, content)}
            />
          </div>
          
          <div className="preview-section">
            <PreviewPane files={project.files} />
          </div>
        </div>
      )}
    </div>
  );
}
```

### Code Editor Component  
```tsx
// src/components/CodeEditor.tsx
import React from 'react';
import Editor from '@monaco-editor/react';

interface CodeEditorProps {
  fileName: string;
  content: string;
  onChange: (content: string) => void;
}

export default function CodeEditor({ fileName, content, onChange }: CodeEditorProps) {
  const getLanguage = (fileName: string) => {
    const ext = fileName.split('.').pop();
    switch (ext) {
      case 'html': return 'html';
      case 'css': return 'css';
      case 'js': return 'javascript';
      default: return 'plaintext';
    }
  };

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
          wordWrap: 'on'
        }}
      />
    </div>
  );
}
```

### Live Preview Component
```tsx
// src/components/PreviewPane.tsx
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
    // Create blob URL for preview
    const htmlFile = files.find(f => f.name.endsWith('.html'));
    if (!htmlFile) return;

    let htmlContent = htmlFile.content;

    // Inject CSS
    const cssFile = files.find(f => f.name.endsWith('.css'));
    if (cssFile) {
      htmlContent = htmlContent.replace(
        '</head>',
        `<style>${cssFile.content}</style></head>`
      );
    }

    // Inject JavaScript
    const jsFile = files.find(f => f.name.endsWith('.js'));
    if (jsFile) {
      htmlContent = htmlContent.replace(
        '</body>',
        `<script>${jsFile.content}</script></body>`
      );
    }

    const blob = new Blob([htmlContent], { type: 'text/html' });
    const url = URL.createObjectURL(blob);
    setPreviewUrl(url);

    return () => URL.revokeObjectURL(url);
  }, [files]);

  return (
    <div className="preview-pane">
      <div className="preview-header">
        <span>Live Preview</span>
      </div>
      <iframe
        src={previewUrl}
        className="preview-iframe"
        title="Website Preview"
        sandbox="allow-scripts"
      />
    </div>
  );
}
```

## 🚀 Development Setup

### Docker Compose for Easy Setup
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
    depends_on:
      - ollama

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    volumes:
      - ./frontend:/app
      - /app/node_modules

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

### Quick Start Commands
```bash
# Clone and setup
git clone <repo>
cd lovable-simple

# Start all services
docker-compose up -d

# Pull DeepSeek model
docker exec -it lovable-simple-ollama-1 ollama pull deepseek-coder

# Access the application
open http://localhost:3000
```

## 🎯 Core User Flow

1. **User enters prompt**: "Create a landing page for a coffee shop"
2. **AI generates**: HTML, CSS, JS files for a complete coffee shop website
3. **User previews**: Live preview shows the generated website
4. **User edits**: Can modify code in Monaco editor
5. **User exports**: Download files or copy code

## 📦 Key Features

- ✅ Natural language to website generation
- ✅ Live code preview
- ✅ Monaco code editor
- ✅ File tree navigation
- ✅ Export functionality
- ✅ Local AI (no API keys needed)
- ✅ Zero setup (Docker compose)
- ❌ No user accounts
- ❌ No collaboration
- ❌ No deployment
- ❌ No version control
- ❌ No billing

This simplified architecture focuses purely on the core AI generation experience while removing all enterprise complexity. Perfect for learning and experimenting with AI-powered web development! 