import React, { useState } from 'react';
import { ChevronDown, ChevronUp, Wand2 } from 'lucide-react';

export default function FindingCard({ finding, onSelectForEnhancement }) {
  const [expanded, setExpanded] = useState(false);
  
  const severityClass = (finding.severity || 'info').toLowerCase();

  return (
    <div className={`finding-card severity-${severityClass}`}>
      <div className="finding-header" onClick={() => setExpanded(!expanded)}>
        <div className="finding-title-row">
          <span className={`severity-tag severity-${severityClass}`}>
            {(finding.severity || 'INFO').toUpperCase()}
          </span>
          <span className="finding-rule">{finding.rule}</span>
          {finding.is_heuristic && <span className="heuristic-pill">Heuristic</span>}
          {finding.analyzer_name && (
            <span className="analyzer-pill">{finding.analyzer_name}</span>
          )}
        </div>

        <div className="finding-location">
          <code>{finding.path || 'Repository architecture'}{finding.line ? `:${finding.line}` : ''}</code>
        </div>
      </div>

      <div className="finding-evidence">
        <pre>{finding.evidence}</pre>
      </div>

      {expanded && (
        <div className="finding-details">
          {finding.explanation && (
            <div className="detail-section">
              <strong>Explanation:</strong>
              <p>{finding.explanation}</p>
            </div>
          )}
          {finding.recommendation && (
            <div className="detail-section">
              <strong>Recommendation:</strong>
              <p>{finding.recommendation}</p>
            </div>
          )}
        </div>
      )}

      <div className="finding-footer">
        <button 
          className="expand-btn" 
          onClick={() => setExpanded(!expanded)}
        >
          {expanded ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
          {expanded ? 'Collapse details' : 'View explanation and fix'}
        </button>

        {finding.path && onSelectForEnhancement && (
          <button 
            className="fix-with-ai-btn"
            onClick={() => onSelectForEnhancement(finding.path, finding.recommendation || `Fix ${finding.rule}`)}
          >
            <Wand2 size={12} />
            Propose fix
          </button>
        )}
      </div>
    </div>
  );
}
