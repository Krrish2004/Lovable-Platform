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