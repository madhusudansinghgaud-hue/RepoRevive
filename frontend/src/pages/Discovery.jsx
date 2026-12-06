import React, { useState } from 'react';
import {
  AlertCircle,
  CalendarDays,
  CheckCircle2,
  ExternalLink,
  GitFork,
  Import,
  Search,
  Star
} from 'lucide-react';
import { request } from '../api';
import RiskBadge from '../components/RiskBadge';

export default function Discovery({ setView, setSelectedRepo }) {
  const [query, setQuery] = useState('stars:>10');
  const [language, setLanguage] = useState('');
  const [sort, setSort] = useState('updated');
  const [order, setOrder] = useState('asc');
  const [searchResults, setSearchResults] = useState([]);
  const [directUrl, setDirectUrl] = useState('');

  const [searching, setSearching] = useState(false);
  const [importing, setImporting] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  const handleSearch = async e => {
    if (e) e.preventDefault();
    setSearching(true);
    setError('');
    setSuccessMsg('');
    try {
      const params = new URLSearchParams({
        q: query || 'stars:>5',
        language: language || '',
        sort,
        order,
        page: '1',
        per_page: '20'
      });
      const data = await request(`/discovery?${params.toString()}`);
      setSearchResults(data);
      if (!data.length) {
        setSuccessMsg('No repositories matched those search criteria.');
      }
    } catch (err) {
      setError(err.message || 'GitHub search failed.');
    } finally {
      setSearching(false);
    }
  };

  const handleImport = async repoUrl => {
    const urlToImport = repoUrl || directUrl;
    if (!urlToImport) {
      setError('Provide a GitHub repository URL.');
      return;
    }
    setImporting(true);
    setError('');
    setSuccessMsg('');
    try {
      const repo = await request('/repositories', {
        method: 'POST',
        body: { url: urlToImport }
      });
      setSelectedRepo(repo);
      setSuccessMsg(`Imported ${repo.name}. Opening analysis.`);
      setTimeout(() => {
        setView('repository');
      }, 800);
    } catch (err) {
      setError(err.message || 'Import failed. Verify the URL is public and valid.');
    } finally {
      setImporting(false);
    }
  };

  return (
    <div className="page-discovery">
      <div className="page-header">
        <h1>Repository discovery</h1>
        <p className="subtitle">
          Search GitHub for dormant projects or import a public repository by URL.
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

      <div className="import-card">
        <h3>
          <Import size={16} />
          Import a repository
        </h3>
        <p className="import-desc">
          Enter a public GitHub URL to capture an immutable snapshot and analyze it immediately.
        </p>
        <div className="import-row">
          <input
            type="text"
            className="input-field"
            placeholder="https://github.com/psf/requests or owner/repo"
            value={directUrl}
            onChange={e => setDirectUrl(e.target.value)}
            disabled={importing}
          />
          <button
            className="primary-btn import-btn"
            onClick={() => handleImport(directUrl)}
            disabled={importing || !directUrl.trim()}
          >
            {importing ? 'Importing snapshot' : 'Import snapshot'}
          </button>
        </div>
      </div>

      <div className="search-filter-card">
        <h3>
          <Search size={16} />
          Find dormant repositories
        </h3>
        <form onSubmit={handleSearch} className="search-filters-grid">
          <div className="filter-group">
            <label>Search query</label>
            <input
              type="text"
              placeholder="e.g. stars:>50 archived:true"
              value={query}
              onChange={e => setQuery(e.target.value)}
            />
          </div>

          <div className="filter-group">
            <label>Language</label>
            <select value={language} onChange={e => setLanguage(e.target.value)}>
              <option value="">All languages</option>
              <option value="Python">Python</option>
              <option value="JavaScript">JavaScript</option>
              <option value="TypeScript">TypeScript</option>
              <option value="Java">Java</option>
              <option value="Go">Go</option>
              <option value="Rust">Rust</option>
              <option value="C">C</option>
              <option value="C++">C++</option>
              <option value="PHP">PHP</option>
              <option value="Ruby">Ruby</option>
            </select>
          </div>

          <div className="filter-group">
            <label>Sort by</label>
            <select value={sort} onChange={e => setSort(e.target.value)}>
              <option value="updated">Last updated (dormancy)</option>
              <option value="stars">Stars</option>
              <option value="forks">Forks</option>
            </select>
          </div>

          <div className="filter-group">
            <label>Order</label>
            <select value={order} onChange={e => setOrder(e.target.value)}>
              <option value="asc">Oldest first</option>
              <option value="desc">Newest first</option>
            </select>
          </div>

          <div className="filter-group submit-group">
            <button type="submit" className="primary-btn search-btn" disabled={searching}>
              {searching ? 'Searching GitHub' : 'Search repositories'}
            </button>
          </div>
        </form>
      </div>

      <div className="discovery-results-section">
        <div className="results-header">
          <h3>Discovered repositories</h3>
          <span className="count-badge">{searchResults.length}</span>
        </div>

        {searching ? (
          <div className="page-loading-state">
            <div className="spinner"></div>
            <p>Scanning GitHub and calculating risk scores</p>
          </div>
        ) : searchResults.length === 0 ? (
          <div className="empty-panel">
            <p>Run a search to find repositories with recovery potential.</p>
          </div>
        ) : (
          <div className="results-grid">
            {searchResults.map((repo, idx) => (
              <div key={idx} className="repo-card">
                <div className="repo-card-top">
                  <div className="repo-card-title">
                    <h4>{repo.name}</h4>
                    <span className="lang-pill">{repo.language || 'Generic'}</span>
                  </div>
                  <RiskBadge
                    score={repo.risk}
                    category={repo.risk?.category}
                    details={repo.risk}
                  />
                </div>

                <p className="repo-description">
                  {repo.description || 'No description provided by the author.'}
                </p>

                {repo.risk?.evidence?.length > 0 && (
                  <div className="risk-evidence-box">
                    <strong>Risk evidence</strong>
                    <ul>
                      {repo.risk.evidence.slice(0, 2).map((ev, i) => (
                        <li key={i}>{ev}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="repo-card-meta">
                  <span>
                    <Star size={12} />
                    {repo.stars}
                  </span>
                  <span>
                    <GitFork size={12} />
                    {repo.forks}
                  </span>
                  <span>
                    <CalendarDays size={12} />
                    {repo.pushed_at ? repo.pushed_at.slice(0, 10) : 'Unknown'}
                  </span>
                </div>

                <div className="repo-card-footer">
                  <a
                    href={repo.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="view-gh-link"
                  >
                    View on GitHub
                    <ExternalLink size={12} />
                  </a>
                  <button
                    className="primary-btn-sm import-action-btn"
                    onClick={() => handleImport(repo.url)}
                    disabled={importing}
                  >
                    Import and analyze
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
