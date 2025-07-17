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