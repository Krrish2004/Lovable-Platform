import React, { useState } from 'react';
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Paperclip, Globe, ArrowUp, Loader2 } from "lucide-react";
import Editor from '@monaco-editor/react';
import { apiService, GeneratedProject, ProjectFile } from '@/services/api';
import { useToast } from "@/hooks/use-toast";

const Workspace = () => {
  const [prompt, setPrompt] = useState('');
  const [project, setProject] = useState<GeneratedProject | null>(null);
  const [activeFile, setActiveFile] = useState<string>('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [previewUrl, setPreviewUrl] = useState<string>('');
  const { toast } = useToast();

  const handleGenerate = async () => {
    if (!prompt.trim() || isGenerating) return;

    setIsGenerating(true);
    try {
      const result = await apiService.generateWebsite(prompt.trim());
      setProject(result);
      setActiveFile(result.files[0]?.name || '');
      updatePreview(result.files);
      
      toast({
        title: "Website Generated!",
        description: `Created ${result.files.length} files for: ${result.description}`,
      });
    } catch (error) {
      console.error('Generation failed:', error);
      toast({
        title: "Generation Failed",
        description: "Failed to generate website. Please try again.",
        variant: "destructive",
      });
    }
    setIsGenerating(false);
  };

  const handleFileChange = (fileName: string, content: string) => {
    if (!project) return;
    
    const updatedFiles = project.files.map(file =>
      file.name === fileName ? { ...file, content } : file
    );
    
    setProject({ ...project, files: updatedFiles });
    updatePreview(updatedFiles);
  };

  const updatePreview = (files: ProjectFile[]) => {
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
    
    // Clean up previous URL
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
    }
    
    setPreviewUrl(url);
  };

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

  const getActiveFileContent = () => {
    return project?.files.find(f => f.name === activeFile)?.content || '';
  };

  if (!project) {
    return (
      <div className="min-h-screen gradient-lovable flex flex-col items-center justify-center px-4 py-20">
        <div className="max-w-4xl mx-auto text-center space-y-8 animate-fade-in-up">
          {/* Main heading */}
          <div className="space-y-4">
            <h1 className="text-5xl md:text-7xl font-bold text-white leading-tight">
              Build something
              <span className="block bg-gradient-to-r from-white via-blue-100 to-purple-100 bg-clip-text text-transparent">
                Lovable
              </span>
            </h1>
            <p className="text-xl md:text-2xl text-white/90 max-w-2xl mx-auto leading-relaxed">
              Create apps and websites by chatting with AI
            </p>
          </div>

          {/* Search input */}
          <div className="max-w-2xl mx-auto animate-float">
            <div className="glass rounded-2xl p-6 shadow-2xl">
              <div className="relative">
                <Input
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleGenerate()}
                  placeholder="Ask AI to create a landing page for a coffee shop..."
                  className="w-full h-14 pl-4 pr-32 text-lg border-input-border rounded-xl bg-input/50 placeholder:text-muted-foreground/70 focus:ring-2 focus:ring-primary/50 focus:border-transparent transition-all duration-300"
                  disabled={isGenerating}
                />
                <div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center gap-2">
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-8 w-8 p-0 text-muted-foreground hover:text-foreground hover:bg-muted/50"
                  >
                    <Paperclip className="h-4 w-4" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-8 w-8 p-0 text-muted-foreground hover:text-foreground hover:bg-muted/50"
                  >
                    <Globe className="h-4 w-4" />
                  </Button>
                  <Button
                    onClick={handleGenerate}
                    disabled={isGenerating || !prompt.trim()}
                    size="sm"
                    className="h-8 w-8 p-0 bg-primary hover:bg-primary/90 text-primary-foreground rounded-full shadow-lg hover:shadow-xl transition-all duration-300"
                  >
                    {isGenerating ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <ArrowUp className="h-4 w-4" />
                    )}
                  </Button>
                </div>
              </div>
              
              <div className="flex items-center gap-4 mt-4 text-sm text-muted-foreground">
                <div className="flex items-center gap-2">
                  <Paperclip className="h-4 w-4" />
                  <span>Attach</span>
                </div>
                <div className="flex items-center gap-2">
                  <Globe className="h-4 w-4" />
                  <span>Public</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="h-screen flex flex-col bg-background">
      {/* Header */}
      <div className="bg-card border-b px-6 py-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold">{project.description}</h2>
            <p className="text-sm text-muted-foreground">Prompt: {project.prompt}</p>
          </div>
          <Button
            onClick={() => setProject(null)}
            variant="outline"
          >
            New Project
          </Button>
        </div>
      </div>

      {/* Main workspace */}
      <div className="flex flex-1 overflow-hidden">
        {/* File tree */}
        <div className="w-64 bg-card border-r overflow-y-auto">
          <div className="p-4">
            <h3 className="text-sm font-medium text-muted-foreground mb-3">Files</h3>
            {project.files.map((file) => (
              <div
                key={file.name}
                onClick={() => setActiveFile(file.name)}
                className={`flex items-center gap-2 px-3 py-2 rounded-md cursor-pointer transition-colors ${
                  activeFile === file.name
                    ? 'bg-primary text-primary-foreground'
                    : 'hover:bg-muted'
                }`}
              >
                <span className="text-sm">📄</span>
                <span className="text-sm">{file.name}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Code editor */}
        <div className="flex-1 flex flex-col">
          <div className="bg-card border-b px-4 py-2">
            <span className="text-sm font-medium">{activeFile}</span>
          </div>
          <div className="flex-1">
            <Editor
              height="100%"
              language={getLanguage(activeFile)}
              value={getActiveFileContent()}
              onChange={(value) => handleFileChange(activeFile, value || '')}
              theme="vs-dark"
              options={{
                minimap: { enabled: false },
                fontSize: 14,
                wordWrap: 'on',
                automaticLayout: true,
              }}
            />
          </div>
        </div>

        {/* Live preview */}
        <div className="w-1/2 border-l flex flex-col bg-background">
          <div className="bg-card border-b px-4 py-2">
            <span className="text-sm font-medium">🔍 Live Preview</span>
          </div>
          <div className="flex-1">
            {previewUrl ? (
              <iframe
                src={previewUrl}
                className="w-full h-full border-none bg-white"
                title="Website Preview"
                sandbox="allow-scripts allow-same-origin"
              />
            ) : (
              <div className="flex items-center justify-center h-full text-muted-foreground">
                <p>No HTML file to preview</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Workspace; 