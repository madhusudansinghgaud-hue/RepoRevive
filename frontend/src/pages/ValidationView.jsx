import React, { useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FlaskConical,
  Lock,
  Play,
  ShieldCheck
} from 'lucide-react';
import { request } from '../api';

export default function ValidationView({ 
  selectedRepo, 
  setView, 
  currentProposal, 
  setCurrentProposal 
}) {
  const [validating, setValidating] = useState(false);
  const [runningRegression, setRunningRegression] = useState(false);
  const [manualAck, setManualAck] = useState(false);
  const [manualReason, setManualReason] = useState('');
  const [submittingManual, setSubmittingManual] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  const handleSyntaxCheck = async () => {
    if (!currentProposal) return;
    setValidating(true);
    setError('');
    setSuccessMsg('');
    try {
      const updated = await request(`/proposals/${currentProposal.id}/validate`, {
        method: 'POST'
      });
      setCurrentProposal(updated);
      if (updated.status === 'failed') {
        setError('Syntax validation failed: ' + (updated.validation_output || 'see logs below.'));
      } else {
        setSuccessMsg('Syntax validation completed: ' + (updated.validation_output || 'Syntax passed.'));
      }
    } catch (err) {
      setError(err.message || 'Syntax validation failed.');
    } finally {
      setValidating(false);
    }
  };

  const handleRegressionCheck = async () => {
    if (!currentProposal) return;
    setRunningRegression(true);
    setError('');
    setSuccessMsg('');
    try {
      const updated = await request(`/proposals/${currentProposal.id}/regression`, {
        method: 'POST'
      });
      setCurrentProposal(updated);
      const overall = updated.regression_data?.overall_status;
      if (updated.status === 'verified') {
        setSuccessMsg('Regression checks passed. The change is verified and ready for export.');
      } else if (overall === 'verified_no_tests') {
        setError('No tests were discovered in this repository, so the change could not be verified. Export remains locked.');
      } else if (overall === 'docker_unavailable') {
        setError('Docker is unavailable, so regression tests could not run. Export remains locked until a passing run completes.');
      } else if (overall === 'baseline_failed') {
        setError("This repository's own test suite already fails before the change, so the enhancement cannot be verified. Export stays locked. Try a repository whose tests pass in the sandbox.");
      } else if (overall === 'unsupported_language') {
        setError('The sandbox has no automated test runner for this language, so the change cannot be verified. Export stays locked.');
      } else {
        setError('Regression checks failed or encountered errors. Review the logs below.');
      }
    } catch (err) {
      setError(err.message || 'Regression check failed to execute.');
    } finally {
      setRunningRegression(false);
    }
  };

  const handleManualVerify = async () => {
    if (!currentProposal || !manualAck) return;
    setSubmittingManual(true);
    setError('');
    setSuccessMsg('');
    try {
      const updated = await request(`/proposals/${currentProposal.id}/manual-verify`, {
        method: 'POST',
        body: { acknowledge: true, reason: manualReason || null }
      });
      setCurrentProposal(updated);
      setSuccessMsg('Manual sign-off recorded. Export is unlocked, but this change is not regression-verified.');
    } catch (err) {
      setError(err.message || 'Manual sign-off failed.');
    } finally {
      setSubmittingManual(false);
    }
  };

  if (!currentProposal) {
    return (
      <div className="empty-panel" style={{ padding: '60px 20px' }}>
        <span className="empty-icon">
          <FlaskConical size={20} />
        </span>
        <h2>No active proposal</h2>
        <p>Create and approve an enhancement proposal before running validation.</p>
        <button className="primary-btn" onClick={() => setView('enhancement')}>
          Go to enhancement
        </button>
      </div>
    );
  }

  const regression = currentProposal.regression_data || {};
  const baseline = regression.baseline || {};
  const changed = regression.changed || {};

  const status = currentProposal.status;
  const reviewDone = !['pending_review', 'rejected'].includes(status);
  const syntaxFailed = status === 'failed';
  const verificationBlocked = ['verification_unavailable', 'verification_incomplete', 'regression_failed'].includes(status);
  const manuallyVerified = status === 'verified_manual';
  const verified = status === 'verified' || manuallyVerified;
  const manualEligible = status === 'verification_incomplete'
    && ['verified_no_tests', 'unsupported_language'].includes(regression.overall_status);

  return (
    <div className="page-validation">
      <div className="page-header">
        <div className="repo-breadcrumbs">
          <span onClick={() => setView('repository')}>{selectedRepo?.name}</span> / 
          <span onClick={() => setView('enhancement')}>Proposal ({currentProposal.path})</span> / 
          <span>Validation</span>
        </div>
        <h1>Sandbox validation</h1>
        <p className="subtitle">
          Compiler syntax checks and regression tests run in a disposable, non-root container with no network.
        </p>
      </div>

      {error && (
        <div className="alert-box alert-error">
          <AlertCircle className="alert-icon" />
          <span>{error}</span>
        </div>
      )}
      {successMsg && (
        <div className="alert-box alert-success">
          <CheckCircle2 className="alert-icon" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* Validation Pipeline Stepper */}
      <div className="validation-pipeline-card">
        <div className="pipeline-steps">
          <div className={`step-item ${reviewDone ? 'step-done' : ''}`}>
            <div className="step-circle">1</div>
            <div className="step-label">Human review</div>
            <div className="step-status">{reviewDone ? 'Approved' : 'Pending'}</div>
          </div>

          <div className="step-arrow" aria-hidden="true" />

          <div className={`step-item ${syntaxFailed ? '' : (['syntax_checked', 'verified', 'verified_manual'].includes(status) || verificationBlocked ? 'step-done' : (status === 'approved' ? 'step-active' : ''))}`}>
            <div className="step-circle">2</div>
            <div className="step-label">Syntax check</div>
            <div className="step-status">
              {syntaxFailed ? 'Failed' : (currentProposal.validation_output ? 'Checked' : (status === 'approved' ? 'Ready' : 'Pending'))}
            </div>
          </div>

          <div className="step-arrow" aria-hidden="true" />

          <div className={`step-item ${verified ? 'step-done' : (verificationBlocked ? '' : (status === 'syntax_checked' ? 'step-active' : ''))}`}>
            <div className="step-circle">3</div>
            <div className="step-label">Regression sandbox</div>
            <div className="step-status">
              {verified ? (manuallyVerified ? 'Manual sign-off' : 'Verified safe') : (verificationBlocked ? 'Not verified' : (status === 'syntax_checked' ? 'Ready to run' : 'Pending'))}
            </div>
          </div>

          <div className="step-arrow" aria-hidden="true" />

          <div className={`step-item ${verified ? 'step-done' : ''}`}>
            <div className="step-circle">4</div>
            <div className="step-label">Export</div>
            <div className="step-status">
              {verified ? 'Unlocked' : 'Locked'}
            </div>
          </div>
        </div>
      </div>

      {/* Step 1: Syntax Validation Card */}
      <div className="validation-section-card">
        <div className="section-card-top">
          <div>
            <h3>1. Compiler syntax validation</h3>
            <p className="sub-text">
              Verifies language syntax without executing imported code on the host machine.
            </p>
          </div>
          <div>
            <button 
              className="primary-btn"
              onClick={handleSyntaxCheck}
              disabled={validating || !['approved', 'failed'].includes(status)}
            >
              <Play size={14} />
              {validating ? 'Parsing AST' : 'Run syntax check'}
            </button>
          </div>
        </div>

        {currentProposal.validation_output && (
          <div className="validation-output-box">
            <strong>Syntax result</strong>
            <p>{currentProposal.validation_output}</p>
          </div>
        )}
      </div>

      {/* Step 2: Docker Regression Testing Card */}
      <div className="validation-section-card">
        <div className="section-card-top">
          <div>
            <h3>2. Hardened regression suite</h3>
            <p className="sub-text">
              Runs baseline and modified test suites in a read-only container with strict CPU and memory quotas.
            </p>
          </div>
          <div>
            <button 
              className="primary-btn"
              onClick={handleRegressionCheck}
              disabled={runningRegression || !['syntax_checked', 'regression_failed', 'verification_unavailable', 'verification_incomplete'].includes(status)}
            >
              <FlaskConical size={14} />
              {runningRegression ? 'Running tests' : 'Run regression suite'}
            </button>
          </div>
        </div>

        {regression.overall_status && (
          <div className="regression-results-wrap">
            <div className="regression-summary-badge">
              Overall status: <span className={`status-pill ${regression.overall_status}`}>{regression.overall_status.replace(/_/g, ' ')}</span>
            </div>

            <div className="regression-comparison-grid">
              <div className="test-column before-col">
                <h4>Baseline (before patch)</h4>
                <div className="test-status-row">
                  Status: <strong className={`val-status-${baseline.status}`}>{baseline.status || 'Not run'}</strong>
                  {baseline.exit_code !== undefined && <span> (exit {baseline.exit_code})</span>}
                </div>
                <pre className="terminal-logs">
                  {baseline.log || 'No baseline test output.'}
                </pre>
              </div>

              <div className="test-column after-col">
                <h4>Enhanced (after patch)</h4>
                <div className="test-status-row">
                  Status: <strong className={`val-status-${changed.status}`}>{changed.status || 'Not run'}</strong>
                  {changed.exit_code !== undefined && <span> (exit {changed.exit_code})</span>}
                </div>
                <pre className="terminal-logs">
                  {changed.log || 'No enhanced test output.'}
                </pre>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Human sign-off for repositories with no automated tests */}
      {manualEligible && (
        <div className="validation-section-card">
          <div className="section-card-top">
            <div>
              <h3>3. Manual sign-off (no automated tests)</h3>
              <p className="sub-text">
                {regression.overall_status === 'unsupported_language'
                  ? 'This language has no automated runner in the sandbox.'
                  : 'No tests were discovered in this repository.'}{' '}
                You may still export, but the change will be marked
                <strong> not regression-verified</strong> and the sign-off is recorded in the audit log.
              </p>
            </div>
          </div>
          <div className="manual-signoff">
            <label className="manual-checkbox">
              <input
                type="checkbox"
                checked={manualAck}
                onChange={e => setManualAck(e.target.checked)}
              />
              <span>
                I understand that no automated regression tests were executed and I accept responsibility for
                approving this enhancement for export.
              </span>
            </label>
            <input
              type="text"
              className="manual-reason"
              placeholder="Optional reason or reviewer note"
              value={manualReason}
              onChange={e => setManualReason(e.target.value)}
            />
            <button
              className="primary-btn"
              onClick={handleManualVerify}
              disabled={!manualAck || submittingManual}
            >
              <AlertTriangle size={14} />
              {submittingManual ? 'Recording sign-off' : 'Approve without automated regression'}
            </button>
          </div>
        </div>
      )}

      {/* Export Unlock CTA */}
      {verified && (
        <div className={`export-unlocked-card ${manuallyVerified ? 'is-manual' : 'is-verified'}`}>
          <div className="unlocked-content">
            <span className="unlocked-icon">
              {manuallyVerified ? <AlertTriangle size={16} /> : <ShieldCheck size={16} />}
            </span>
            <div>
              <h3>{manuallyVerified ? 'Manually approved, not regression-verified' : 'All validation checks passed'}</h3>
              <p>
                {manuallyVerified
                  ? 'No automated tests were available. Export is unlocked by explicit human sign-off and the decision is audit-logged.'
                  : 'The enhancement is verified and ready for export.'}
              </p>
            </div>
          </div>
          <button className="primary-btn export-cta-btn" onClick={() => setView('export')}>
            Proceed to export
            <ArrowRight size={14} />
          </button>
        </div>
      )}

      {!verified && verificationBlocked && (
        <div className="validation-locked-note">
          <Lock size={14} />
          Export stays locked until a real verification result is available.
        </div>
      )}
    </div>
  );
}
