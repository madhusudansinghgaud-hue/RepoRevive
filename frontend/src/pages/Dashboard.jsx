import React, { useState, useEffect } from 'react';
import { AlertCircle, CheckCircle2, FolderOpen, Plus, RefreshCw } from 'lucide-react';
import { request } from '../api';
import RiskBadge from '../components/RiskBadge';

export default function Dashboard({ setView, setSelectedRepo }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchStats = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await request('/dashboard');
      setStats(data);
    } catch (err) {
      setError(err.message || 'Failed to load dashboard metrics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  if (loading) {
    return (
      <div className="page-loading-state">
        <div className="spinner"></div>
        <p>Loading recovery metrics</p>
      </div>
    );
  }

  const formatAction = action => {
    const text = (action || '').replace(/_/g, ' ');
    return text.charAt(0).toUpperCase() + text.slice(1);
  };

  return (
    <div className="page-dashboard">
      <div className="dashboard-header">
        <div>
          <h1>Recovery dashboard</h1>
          <p className="subtitle">Repository health, analysis coverage, and recent activity.</p>
        </div>
        <div className="dashboard-actions">
          <button className="primary-btn" onClick={() => setView('discovery')}>
            <Plus size={15} />
            Import repository
          </button>
          <button className="secondary-btn" onClick={fetchStats}>
            <RefreshCw size={15} />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="alert-box alert-error">
          <AlertCircle className="alert-icon" />
          <span>{error}</span>
        </div>
      )}

      <div className="metrics-grid">
        <div className="metric-card">
          <div className="metric-title">Total repositories</div>
          <div className="metric-value">{stats?.total_repositories || 0}</div>
          <div className="metric-sub">Imported and tracked</div>
        </div>
        <div className="metric-card">
          <div className="metric-title">Issues detected</div>
          <div className="metric-value">{stats?.total_findings || 0}</div>
          <div className="metric-sub">Across all analyzers</div>
        </div>
        <div className="metric-card">
          <div className="metric-title">Approved enhancements</div>
          <div className="metric-value">{stats?.approved_enhancements || 0}</div>
          <div className="metric-sub">Human-reviewed patches</div>
        </div>
        <div className="metric-card">
          <div className="metric-title">Average maintenance risk</div>
          <div className="metric-value">
            {stats?.average_risk_score || 0}
            <span className="unit">/100</span>
          </div>
          <div className="metric-sub">Composite dormancy index</div>
        </div>
      </div>

      <div className="dashboard-content-split">
        <div className="dashboard-panel panel-repos">
          <div className="panel-header">
            <h3>Imported repositories</h3>
            <span className="count-badge">{stats?.repositories?.length || 0}</span>
          </div>

          {!stats?.repositories?.length ? (
            <div className="empty-panel">
              <span className="empty-icon">
                <FolderOpen size={20} />
              </span>
              <p>No repositories imported yet.</p>
              <button className="secondary-btn" onClick={() => setView('discovery')}>
                Search GitHub or import a URL
              </button>
            </div>
          ) : (
            <div className="table-responsive">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Repository</th>
                    <th>Language</th>
                    <th>Risk score</th>
                    <th>Last push</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {stats.repositories.map(repo => (
                    <tr key={repo.id}>
                      <td>
                        <strong>{repo.name}</strong>
                        <div className="repo-sub-meta">
                          {repo.license || 'No license'} · {repo.sha.slice(0, 7)}
                        </div>
                      </td>
                      <td>
                        <span className="lang-pill">{repo.primary_language || 'Mixed'}</span>
                      </td>
                      <td>
                        <RiskBadge
                          score={repo.risk_score}
                          category={repo.risk_details?.category}
                        />
                      </td>
                      <td>
                        {repo.pushed_at
                          ? new Date(repo.pushed_at).toLocaleDateString()
                          : 'Unknown'}
                      </td>
                      <td>
                        <div className="row-actions">
                          <button
                            className="action-btn-small primary"
                            onClick={() => {
                              setSelectedRepo(repo);
                              setView('repository');
                            }}
                          >
                            Analyze
                          </button>
                          <button
                            className="action-btn-small secondary"
                            onClick={() => {
                              setSelectedRepo(repo);
                              setView('enhancement');
                            }}
                          >
                            Enhance
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="dashboard-panel panel-activity">
          <div className="panel-header">
            <h3>Recent activity</h3>
          </div>
          {!stats?.recent_activity?.length ? (
            <div className="empty-panel">
              <p>No recent activity recorded.</p>
            </div>
          ) : (
            <div className="activity-timeline">
              {stats.recent_activity.map(act => (
                <div key={act.id} className="activity-item">
                  <div className="activity-dot"></div>
                  <div className="activity-body">
                    <div className="activity-action">
                      <strong>{formatAction(act.action)}</strong>
                    </div>
                    <div className="activity-time">
                      {new Date(act.created_at).toLocaleTimeString([], {
                        hour: '2-digit',
                        minute: '2-digit'
                      })}{' '}
                      · {new Date(act.created_at).toLocaleDateString()}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
