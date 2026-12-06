import React, { useState } from 'react';
import { FileCode2 } from 'lucide-react';

export default function DiffViewer({ diffText, oldContent, newContent, filePath }) {
  const [mode, setMode] = useState('side-by-side'); // 'side-by-side' or 'unified'

  if (!diffText && !oldContent && !newContent) {
    return <div className="diff-empty">No diff or content changes available.</div>;
  }

  const oldLines = (oldContent || '').split('\n');
  const newLines = (newContent || '').split('\n');

  // Parse unified diff lines
  const unifiedLines = (diffText || '').split('\n');

  return (
    <div className="diff-viewer-wrapper">
      <div className="diff-header">
        <div className="diff-file-info">
          <FileCode2 size={13} />
          <span className="file-path">{filePath || 'Modified file'}</span>
        </div>
        <div className="diff-controls">
          <button 
            className={`diff-toggle-btn ${mode === 'side-by-side' ? 'active' : ''}`}
            onClick={() => setMode('side-by-side')}
          >
            Side by side
          </button>
          <button 
            className={`diff-toggle-btn ${mode === 'unified' ? 'active' : ''}`}
            onClick={() => setMode('unified')}
          >
            Unified diff
          </button>
        </div>
      </div>

      {mode === 'unified' ? (
        <div className="unified-diff-container">
          <pre className="unified-pre">
            {unifiedLines.map((line, idx) => {
              let lineClass = 'diff-line-context';
              if (line.startsWith('+') && !line.startsWith('+++')) lineClass = 'diff-line-add';
              else if (line.startsWith('-') && !line.startsWith('---')) lineClass = 'diff-line-del';
              else if (line.startsWith('@@')) lineClass = 'diff-line-hunk';

              return (
                <div key={idx} className={`diff-line ${lineClass}`}>
                  <span className="line-num">{idx + 1}</span>
                  <span className="line-content">{line}</span>
                </div>
              );
            })}
          </pre>
        </div>
      ) : (
        <div className="side-by-side-diff-container">
          <div className="diff-pane before-pane">
            <div className="pane-header">Original snapshot (immutable)</div>
            <pre className="pane-pre">
              {oldLines.map((line, i) => (
                <div key={i} className="split-line">
                  <span className="split-num">{i + 1}</span>
                  <span className="split-code">{line}</span>
                </div>
              ))}
            </pre>
          </div>
          <div className="diff-pane after-pane">
            <div className="pane-header">Proposed version</div>
            <pre className="pane-pre">
              {newLines.map((line, i) => (
                <div key={i} className="split-line split-added">
                  <span className="split-num">{i + 1}</span>
                  <span className="split-code">{line}</span>
                </div>
              ))}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
