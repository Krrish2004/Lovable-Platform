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