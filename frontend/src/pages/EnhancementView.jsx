import React, { useState, useEffect } from 'react';
import {
  AlertCircle,
  ArrowRight,
  Check,
  RotateCcw,
  Sparkles,
  X
} from 'lucide-react';
import { request } from '../api';
import DiffViewer from '../components/DiffViewer';

export default function EnhancementView({ 
  selectedRepo, 
  setView, 
  enhancementTarget, 
  currentProposal, 
  setCurrentProposal 
}) {
  const [filePath, setFilePath] = useState(enhancementTarget?.path || '');
  const [instruction, setInstruction] = useState(
    enhancementTarget?.instruction || 'Refactor and improve code maintainability, security, and exception handling without changing external behavior'
  );
  const [aiProvider, setAiProvider] = useState('openai');
  const [manualReplacement, setManualReplacement] = useState('');
  const [useManual, setUseManual] = useState(false);
  
  const [generating, setGenerating] = useState(false);
  const [reviewing, setReviewing] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const [feedback, setFeedback] = useState('');

  // Update file path if passed from target
  useEffect(() => {
    if (enhancementTarget?.path) {
      setFilePath(enhancementTarget.path);
    }
    if (enhancementTarget?.instruction) {
      setInstruction(enhancementTarget.instruction);
    }
  }, [enhancementTarget]);

  const handleGenerateProposal = async () => {
    if (!selectedRepo) {
      setError('Please select a repository first.');
      return;
    }
    if (!filePath.trim()) {
      setError('Please specify a target file path.');
      return;
    }

    const target = filePath.trim().toLowerCase();
    const looksBinary =
      /(^|\/)(\.ds_store|thumbs\.db|desktop\.ini)$/.test(target) ||
      /\.(png|jpe?g|gif|webp|ico|bmp|tiff|pdf|zip|gz|tgz|tar|7z|rar|bz2|xz|exe|dll|so|dylib|bin|class|pyc|pyo|woff2?|ttf|otf|eot|mp3|mp4|mov|avi|mkv|wav|flac|db|sqlite3?|vhdx|iso)$/.test(target);
    if (looksBinary) {
      setError('That looks like a binary or metadata file, not source code. Choose a code file such as .py, .js, .ts, .go, or .java.');
      return;
    }

    if (useManual && !manualReplacement.trim()) {
      setError('Paste the complete replacement file content, or uncheck the manual replacement option.');
      return;
    }

    setGenerating(true);
    setError('');
    setSuccessMsg('');
    try {
      const payload = {
        repository_id: selectedRepo.id,
        path: filePath.trim(),
        instruction: instruction.trim(),
        ai_provider: useManual ? 'manual' : aiProvider,
        replacement: useManual && manualReplacement.trim() ? manualReplacement : null
      };

      const proposal = await request('/proposals', {
        method: 'POST',
        body: payload
      });

      setCurrentProposal(proposal);
      setSuccessMsg('Proposal generated. Review the diff before approving.');
    } catch (err) {
      setError(err.message || 'Failed to generate enhancement proposal.');
    } finally {
      setGenerating(false);
    }
  };

  const handleReview = async (approve) => {
    if (!currentProposal) return;
    setReviewing(true);
    setError('');
    setSuccessMsg('');
    try {
      const updated = await request(`/proposals/${currentProposal.id}/reviews`, {
        method: 'POST',
        body: {
          approve,
          patch_hash: currentProposal.patch_hash,
          feedback: feedback || null
        }
      });
      setCurrentProposal(updated);
      setSuccessMsg(approve ? 'Proposal approved. Continue to validation.' : 'Proposal rejected.');
    } catch (err) {
      setError(err.message || 'Review submission failed.');
    } finally {
      setReviewing(false);
    }
  };

  const handleRollback = async () => {
    if (!currentProposal) return;
    if (!confirm('Are you sure you want to rollback this enhancement?')) return;
    try {
      const updated = await request(`/proposals/${currentProposal.id}/rollback`, {
        method: 'POST',
        body: { reason: 'User requested rollback in UI' }
      });
      setCurrentProposal(updated);
      setSuccessMsg('Proposal rolled back.');
    } catch (err) {
      setError(err.message || 'Rollback failed.');
    }
  };

  if (!selectedRepo) {
    return (
      <div className="empty-panel" style={{ padding: '60px 20px' }}>
        <span className="empty-icon">
          <Sparkles size={20} />
        </span>
        <h2>No repository selected</h2>
        <p>Choose a repository from the dashboard or discovery before creating a proposal.</p>
        <button className="primary-btn" onClick={() => setView('dashboard')}>
          Go to dashboard
        </button>
      </div>
    );
  }

  return (
    <div className="page-enhancement">
      <div className="page-header">
        <div className="repo-breadcrumbs">
          <span onClick={() => setView('repository')}>{selectedRepo.name}</span> / <span>Enhancement</span>
        </div>
        <h1>Assisted code enhancement</h1>
        <p className="subtitle">
          Propose, inspect, and review a focused source change. Nothing advances without an explicit decision.
        </p>
      </div>

      {error && (
        <div className="alert-box alert-error">
          <AlertCircle className="alert-icon" />
          <span>{error}</span>
        </div>
      )}
      {successMsg && <div className="alert-box alert-success">{successMsg}</div>}

      {/* Proposal Request Form */}
      <div className="enhancement-form-card">
        <h3>1. Propose a code change</h3>
        <div className="form-grid">
          <div className="form-group">
            <label>Target file path</label>
            <input
              type="text"
              placeholder="e.g. src/utils.py or package.json"
              value={filePath}
              onChange={e => setFilePath(e.target.value)}
              disabled={generating}
            />
          </div>

          <div className="form-group">
            <label>AI provider</label>
            <select 
              value={aiProvider} 
              onChange={e => {
                const provider = e.target.value;
                setAiProvider(provider);
                if (provider === 'manual') setUseManual(true);
              }}
              disabled={generating}
            >
              <option value="openai">OpenAI (requires OPENAI_API_KEY)</option>
              <option value="gemini">Google Gemini (requires GEMINI_API_KEY)</option>
              <option value="ollama">Ollama (local server)</option>
              <option value="manual">Manual code replacement only</option>
            </select>
            <small className="field-hint">
              Cloud providers need a matching API key in the backend <code>.env</code>. Without a key, choose manual replacement.
            </small>
          </div>
        </div>

        <div className="form-group">
          <label>Improvement instruction</label>
          <textarea
            rows="2"
            value={instruction}
            onChange={e => setInstruction(e.target.value)}
            placeholder="Describe the desired refactoring, security fix, or language modernization."
            disabled={generating}
          ></textarea>
        </div>

        <div className="manual-override-toggle">
          <label>
            <input 
              type="checkbox" 
              checked={useManual}
              onChange={e => setUseManual(e.target.checked)}
            />
            Provide a manual replacement instead of a generated one
          </label>
        </div>

        {useManual && (
          <div className="form-group">
            <label>Complete replacement code</label>
            <textarea
              rows="6"
              className="code-textarea"
              placeholder="Paste the complete updated file content."
              value={manualReplacement}
              onChange={e => setManualReplacement(e.target.value)}
            ></textarea>
          </div>
        )}

        <div className="form-actions">
          <button 
            className="primary-btn generate-btn" 
            onClick={handleGenerateProposal}
            disabled={generating || !filePath.trim() || (useManual && !manualReplacement.trim())}
          >
            <Sparkles size={15} />
            {generating ? 'Retrieving context and generating diff' : 'Generate proposal'}
          </button>
        </div>
      </div>

      {/* Active Proposal Review & Diff View */}
      {currentProposal && (
        <div className="active-proposal-card">
          <div className="proposal-card-header">
            <div>
              <h3>2. Review and verify</h3>
              <p className="proposal-meta-sub">
                Target: <code>{currentProposal.path}</code>
                <span className={`status-badge status-${currentProposal.status}`}>
                  {currentProposal.status.replace(/_/g, ' ')}
                </span>
                Patch hash: <code>{currentProposal.patch_hash.slice(0, 12)}</code>
              </p>
            </div>

            <div className="proposal-top-actions">
              {currentProposal.status === 'approved' && (
                <button className="primary-btn-sm" onClick={() => setView('validation')}>
                  Proceed to validation
                  <ArrowRight size={13} />
                </button>
              )}
              {currentProposal.status !== 'rolled_back' && (
                <button className="danger-btn-sm" onClick={handleRollback}>
                  <RotateCcw size={13} />
                  Rollback
                </button>
              )}
            </div>
          </div>

          {/* Side-by-Side Diff Component */}
          <DiffViewer 
            diffText={currentProposal.diff}
            oldContent={currentProposal.old_content}
            newContent={currentProposal.replacement}
            filePath={currentProposal.path}
          />

          {/* Approval Controls */}
          {currentProposal.status === 'pending_review' && (
            <div className="review-action-box">
              <h4>Review decision</h4>
              <p>Every proposal requires an explicit human approval before validation or export.</p>
              
              <div className="feedback-input-row">
                <input
                  type="text"
                  placeholder="Optional review feedback or revision note"
                  value={feedback}
                  onChange={e => setFeedback(e.target.value)}
                  disabled={reviewing}
                />
              </div>

              <div className="review-buttons-row">
                <button 
                  className="primary-btn approve-btn"
                  onClick={() => handleReview(true)}
                  disabled={reviewing}
                >
                  <Check size={15} />
                  Approve changes
                </button>
                <button 
                  className="danger-btn reject-btn"
                  onClick={() => handleReview(false)}
                  disabled={reviewing}
                >
                  <X size={15} />
                  Reject proposal
                </button>
              </div>
            </div>
          )}

          {currentProposal.status === 'approved' && (
            <div className="validation-prompt-box">
              <h4>Proposal approved</h4>
              <p>Next, check syntax and run the regression suite in an isolated container.</p>
              <button className="primary-btn" onClick={() => setView('validation')}>
                Launch validation
                <ArrowRight size={14} />
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
