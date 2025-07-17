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