import React, { useState, useEffect } from 'react';
import {
  AlertCircle,
  BarChart3,
  CheckCircle2,
  FileCode2,
  FolderOpen,
  Search,
  Wand2
} from 'lucide-react';
import { request } from '../api';
import RiskBadge from '../components/RiskBadge';
import FindingCard from '../components/FindingCard';

export default function RepositoryView({ 
  selectedRepo, 
  setSelectedRepo, 
  setView, 
  setEnhancementTarget 
}) {
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState('');
  const [severityFilter, setSeverityFilter] = useState('ALL');
  const [activeTab, setActiveTab] = useState('findings'); // 'findings', 'files', 'languages'

  const fetchAnalysis = async () => {
    if (!selectedRepo) return;
    setLoading(true);
    setError('');
    try {
      const data = await request(`/repositories/${selectedRepo.id}/analyses/latest`);
      setAnalysis(data);
    } catch (err) {
      // Latest analysis might not exist yet
      setAnalysis(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAnalysis();
  }, [selectedRepo]);

  const handleRunAnalysis = async () => {
    if (!selectedRepo) return;
    setAnalyzing(true);
    setError('');
    try {
      const result = await request(`/repositories/${selectedRepo.id}/analyses`, {
        method: 'POST'
      });
      setAnalysis(result);
    } catch (err) {
      setError(err.message || 'Analysis failed to execute.');
    } finally {
      setAnalyzing(false);
    }
  };

  if (!selectedRepo) {
    return (
      <div className="empty-panel" style={{ padding: '60px 20px' }}>
        <span className="empty-icon">
          <FolderOpen size={20} />
        </span>
        <h2>No repository selected</h2>
        <p>Choose a repository from the dashboard or import a new one.</p>
        <button className="primary-btn" onClick={() => setView('discovery')}>
          Go to discovery
        </button>
      </div>
    );
  }

  const findingsList = analysis?.findings || [];
  const filteredFindings = findingsList.filter(f => {
    if (severityFilter === 'ALL') return true;
    return (f.severity || '').toUpperCase() === severityFilter;
  });

  // Calculate severity counts
  const counts = {
    CRITICAL: findingsList.filter(f => (f.severity || '').toUpperCase() === 'CRITICAL').length,
    HIGH: findingsList.filter(f => (f.severity || '').toUpperCase() === 'HIGH').length,
    MEDIUM: findingsList.filter(f => (f.severity || '').toUpperCase() === 'MEDIUM').length,
    LOW: findingsList.filter(f => (f.severity || '').toUpperCase() === 'LOW').length,
    INFO: findingsList.filter(f => (f.severity || '').toUpperCase() === 'INFO').length,
  };

  // Language percentage calculations
  const languages = analysis?.languages || {};
  const totalFiles = Object.values(languages).reduce((a, b) => a + b, 0);

  return (
    <div className="page-repository">
      {/* Header Info */}
      <div className="repo-header-card">
        <div className="repo-header-main">
          <div>
            <div className="repo-breadcrumbs">
              <span onClick={() => setView('dashboard')}>Dashboard</span> / <span>{selectedRepo.name}</span>
            </div>
            <h1>{selectedRepo.name}</h1>
            <p className="repo-commit-info">
              Commit SHA: <code>{selectedRepo.sha}</code> · Default branch: <code>{selectedRepo.default_branch || 'main'}</code>
            </p>
          </div>
          <div>
            <RiskBadge score={selectedRepo.risk_score} category={selectedRepo.risk_details?.category} details={selectedRepo.risk_details} />
          </div>
        </div>

        <div className="repo-meta-strip">
          <div className="meta-item">
            <span className="meta-label">License</span>
            <span className="meta-val">{selectedRepo.license || 'Unspecified'}</span>
          </div>
          <div className="meta-item">
            <span className="meta-label">Primary language</span>
            <span className="meta-val">{selectedRepo.primary_language || 'Mixed'}</span>
          </div>
          <div className="meta-item">
            <span className="meta-label">Files analyzed</span>
            <span className="meta-val">{analysis?.paths?.length || 'Not analyzed'}</span>
          </div>
          <div className="meta-item">
            <span className="meta-label">Issues detected</span>
            <span className="meta-val">{findingsList.length}</span>
          </div>
          <div className="meta-actions">
            <button 
              className="primary-btn run-analysis-btn"
              onClick={handleRunAnalysis}
              disabled={analyzing}
            >
              {analyzing ? 'Running analysis' : (analysis ? 'Re-run analysis' : 'Run analysis')}
            </button>
          </div>
        </div>
      </div>

      {error && (
        <div className="alert-box alert-error">
          <AlertCircle className="alert-icon" />
          <span>{error}</span>
        </div>
      )}

      {loading && !analysis && (
        <div className="page-loading-state">
          <div className="spinner"></div>
          <p>Loading latest analysis</p>
        </div>
      )}

      {/* Tabs */}
      <div className="repo-nav-tabs">
        <button 
          className={`repo-tab ${activeTab === 'findings' ? 'active' : ''}`}
          onClick={() => setActiveTab('findings')}
        >
          <Search size={13} />
          Detected issues ({findingsList.length})
        </button>
        <button 
          className={`repo-tab ${activeTab === 'languages' ? 'active' : ''}`}
          onClick={() => setActiveTab('languages')}
        >
          <BarChart3 size={13} />
          Languages ({Object.keys(languages).length})
        </button>
        <button 
          className={`repo-tab ${activeTab === 'files' ? 'active' : ''}`}
          onClick={() => setActiveTab('files')}
        >
          <FolderOpen size={13} />
          File explorer ({analysis?.paths?.length || 0})
        </button>
      </div>

      {/* Tab: Findings */}
      {activeTab === 'findings' && (
        <div className="tab-pane-findings">
          {findingsList.length > 0 && (
            <div className="severity-filter-bar">
              <span className="filter-label">Filter severity</span>
              <button 
                className={`filter-pill ${severityFilter === 'ALL' ? 'active' : ''}`}
                onClick={() => setSeverityFilter('ALL')}
              >
                All ({findingsList.length})
              </button>
              <button 
                className={`filter-pill pill-critical ${severityFilter === 'CRITICAL' ? 'active' : ''}`}
                onClick={() => setSeverityFilter('CRITICAL')}
              >
                Critical ({counts.CRITICAL})
              </button>
              <button 
                className={`filter-pill pill-high ${severityFilter === 'HIGH' ? 'active' : ''}`}
                onClick={() => setSeverityFilter('HIGH')}
              >
                High ({counts.HIGH})
              </button>
              <button 
                className={`filter-pill pill-medium ${severityFilter === 'MEDIUM' ? 'active' : ''}`}
                onClick={() => setSeverityFilter('MEDIUM')}
              >
                Medium ({counts.MEDIUM})
              </button>
              <button 
                className={`filter-pill pill-low ${severityFilter === 'LOW' ? 'active' : ''}`}
                onClick={() => setSeverityFilter('LOW')}
              >
                Low ({counts.LOW})
              </button>
            </div>
          )}

          {!analysis ? (
            <div className="empty-panel">
              <p>This repository has not been analyzed yet.</p>
              <button className="primary-btn" onClick={handleRunAnalysis} disabled={analyzing}>
                {analyzing ? 'Analyzing' : 'Run full analysis'}
              </button>
            </div>
          ) : filteredFindings.length === 0 ? (
            <div className="empty-panel">
              <span className="empty-icon">
                <CheckCircle2 size={20} />
              </span>
              <h3>No findings in this category</h3>
              <p>No defects matched the current filter.</p>
            </div>
          ) : (
            <div className="findings-list">
              {filteredFindings.map((f, i) => (
                <FindingCard 
                  key={i} 
                  finding={f}
                  onSelectForEnhancement={(filePath, instruction) => {
                    setEnhancementTarget({ path: filePath, instruction });
                    setView('enhancement');
                  }}
                />
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab: Languages */}
      {activeTab === 'languages' && (
        <div className="tab-pane-languages">
          <div className="languages-card">
            <h3>Language distribution</h3>
            <p className="subtitle">Source files grouped by language across the snapshot.</p>

            <div className="lang-bar-container">
              {Object.entries(languages).map(([lang, count]) => {
                const pct = totalFiles > 0 ? ((count / totalFiles) * 100).toFixed(1) : 0;
                return (
                  <div 
                    key={lang} 
                    className="lang-bar-segment"
                    style={{ width: `${Math.max(pct, 2)}%` }}
                    title={`${lang}: ${count} files (${pct}%)`}
                  ></div>
                );
              })}
            </div>

            <div className="lang-legend-grid">
              {Object.entries(languages).map(([lang, count]) => {
                const pct = totalFiles > 0 ? ((count / totalFiles) * 100).toFixed(1) : 0;
                return (
                  <div key={lang} className="lang-legend-item">
                    <span className="lang-dot"></span>
                    <span className="lang-name">{lang}</span>
                    <span className="lang-count">{count} files</span>
                    <span className="lang-pct">{pct}%</span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* Tab: Files Explorer */}
      {activeTab === 'files' && (
        <div className="tab-pane-files">
          <div className="files-card">
            <h3>Repository files ({analysis?.paths?.length || 0})</h3>
            <div className="files-list">
              {(analysis?.paths || []).map((p, idx) => (
                <div key={idx} className="file-item-row">
                  <span className="file-icon">
                    <FileCode2 size={14} />
                  </span>
                  <span className="file-name">{p}</span>
                  <button 
                    className="enhance-file-shortcut"
                    onClick={() => {
                      setEnhancementTarget({ path: p, instruction: 'Refactor and improve code quality' });
                      setView('enhancement');
                    }}
                  >
                    <Wand2 size={12} />
                    Propose change
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
