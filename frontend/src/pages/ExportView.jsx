import React, { useState } from 'react';
import {
  AlertCircle,
  Archive,
  BarChart3,
  CheckCircle2,
  FileText,
  Lock,
  Newspaper,
  Scale
} from 'lucide-react';
import { downloadFile, request } from '../api';

export default function ExportView({ selectedRepo, currentProposal, setView }) {
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState('');

  if (!currentProposal) {
    return (
      <div className="empty-panel" style={{ padding: '60px 20px' }}>
        <span className="empty-icon">
          <Archive size={20} />
        </span>
        <h2>No proposal to export</h2>
        <p>Complete an enhancement and validate it before exporting.</p>
        <button className="primary-btn" onClick={() => setView('dashboard')}>
          Back to dashboard
        </button>
      </div>
    );
  }

  const isManual = currentProposal.status === 'verified_manual';
  const isVerified = currentProposal.status === 'verified' || isManual;
  const repoLicense = selectedRepo?.license || 'Unspecified';
  const isAllowlistedLicense = ['MIT', 'APACHE-2.0', 'BSD-2-CLAUSE', 'BSD-3-CLAUSE', 'ISC', '0BSD', 'CC0-1.0', 'UNLICENSE'].includes(repoLicense.toUpperCase());

  const handleDownload = async (type, filename) => {
    setDownloading(true);
    setError('');
    try {
      if (type === 'patch') {
        await downloadFile(`/proposals/${currentProposal.id}/export`, filename);
      } else if (type === 'archive') {
        await downloadFile(`/proposals/${currentProposal.id}/archive`, filename);
      } else if (type === 'json_report') {
        const report = await request(`/proposals/${currentProposal.id}/report?format=json`);
        const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        a.click();
        a.remove();
      } else if (type === 'html_report') {
        const html = await request(`/proposals/${currentProposal.id}/report?format=html`, { asText: true });
        const blob = new Blob([html], { type: 'text/html' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        a.click();
        a.remove();
      }
    } catch (err) {
      setError(err.message || 'Download failed.');
    } finally {
      setDownloading(false);
    }
  };

  const statusText = isManual
    ? 'Manually approved, no tests'
    : isVerified
      ? 'Verified by tests'
      : 'Requires verified status';

  return (
    <div className="page-export">
      <div className="page-header">
        <div className="repo-breadcrumbs">
          <span onClick={() => setView('repository')}>{selectedRepo?.name}</span> / 
          <span onClick={() => setView('enhancement')}>Proposal ({currentProposal.path})</span> / 
          <span>Export</span>
        </div>
        <h1>Export and compliance</h1>
        <p className="subtitle">
          Download a unified patch, a revived archive, or an audit report with license and commit attribution intact.
        </p>
      </div>

      {error && (
        <div className="alert-box alert-error">
          <AlertCircle className="alert-icon" />
          <span>{error}</span>
        </div>
      )}

      {isManual && (
        <div className="alert-box alert-error">
          <AlertCircle className="alert-icon" />
          <span>
            <strong>Not regression-verified.</strong> This repository has no automated tests, so export was unlocked by
            explicit human sign-off. The audit report records the manual verification mode.
          </span>
        </div>
      )}

      {/* License Compliance Notice */}
      <div className={`license-compliance-card ${isAllowlistedLicense ? 'license-ok' : 'license-warning'}`}>
        <div className="compliance-icon">
          {isAllowlistedLicense ? <Scale size={20} /> : <AlertCircle size={20} />}
        </div>
        <div className="compliance-body">
          <h4>License notice: {repoLicense}</h4>
          <p>
            {isAllowlistedLicense ? (
              <>Repository license <strong>{repoLicense}</strong> is recognized as a permissive open-source license. Modification and redistribution are compliant.</>
            ) : (
              <>Repository license is <strong>{repoLicense}</strong>. Repositories with custom, ambiguous, or proprietary licenses must remain analysis-only until reuse rights are established.</>
            )}
          </p>
          <div className="attribution-tag">
            Original attribution: <code>{selectedRepo?.name}</code> (commit {selectedRepo?.sha?.slice(0, 8)})
          </div>
        </div>
      </div>

      {/* Export Downloads Grid */}
      <div className="export-grid">
        {/* Card 1: Revived ZIP */}
        <div className={`export-card ${!isVerified || !isAllowlistedLicense ? 'export-disabled' : ''}`}>
          <div className="export-icon">
            <Archive size={20} />
          </div>
          <h3>Revived repository archive</h3>
          <p>
            A complete enhanced codebase as a ZIP archive, including original and enhanced files, REPOREVIVE.patch, and the audit trail.
          </p>
          <div className="export-status">
            {isVerified ? <CheckCircle2 size={12} /> : <Lock size={12} />}
            {statusText}
          </div>
          <button 
            className="primary-btn export-download-btn"
            disabled={downloading || !isVerified || !isAllowlistedLicense}
            onClick={() => handleDownload('archive', `revived_${selectedRepo?.name?.replace('/', '_')}.zip`)}
          >
            {downloading ? 'Preparing archive' : 'Download revived ZIP'}
          </button>
        </div>

        {/* Card 2: Git Patch */}
        <div className={`export-card ${!isVerified || !isAllowlistedLicense ? 'export-disabled' : ''}`}>
          <div className="export-icon">
            <FileText size={20} />
          </div>
          <h3>Unified Git patch</h3>
          <p>
            A standard Git-compatible diff ready to apply to a clean checkout with <code>git apply revive.patch</code>.
          </p>
          <div className="export-status">
            {isVerified ? <CheckCircle2 size={12} /> : <Lock size={12} />}
            {statusText}
          </div>
          <button 
            className="primary-btn export-download-btn"
            disabled={downloading || !isVerified || !isAllowlistedLicense}
            onClick={() => handleDownload('patch', `revive_${selectedRepo?.name?.replace('/', '_')}.patch`)}
          >
            {downloading ? 'Preparing patch' : 'Download Git patch'}
          </button>
        </div>

        {/* Card 3: Machine-Readable JSON Report */}
        <div className="export-card">
          <div className="export-icon">
            <BarChart3 size={20} />
          </div>
          <h3>Structured JSON report</h3>
          <p>
            A machine-readable document covering detected issues, severity breakdown, language metrics, and patch metadata.
          </p>
          <div className="export-status">
            <CheckCircle2 size={12} />
            Ready
          </div>
          <button 
            className="secondary-btn export-download-btn"
            disabled={downloading}
            onClick={() => handleDownload('json_report', `reporevive_report_${selectedRepo?.name?.replace('/', '_')}.json`)}
          >
            Download JSON report
          </button>
        </div>

        {/* Card 4: Human-Readable HTML Report */}
        <div className="export-card">
          <div className="export-icon">
            <Newspaper size={20} />
          </div>
          <h3>Human-readable HTML report</h3>
          <p>
            A self-contained report for stakeholders and engineering leads, with findings tables, risk metrics, and diff highlights.
          </p>
          <div className="export-status">
            <CheckCircle2 size={12} />
            Ready
          </div>
          <button 
            className="secondary-btn export-download-btn"
            disabled={downloading}
            onClick={() => handleDownload('html_report', `reporevive_report_${selectedRepo?.name?.replace('/', '_')}.html`)}
          >
            Download HTML report
          </button>
        </div>
      </div>
    </div>
  );
}
