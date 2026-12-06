import React, { useState } from 'react';
import { AlertCircle, CheckCircle2 } from 'lucide-react';
import { request, setToken } from '../api';
import BrandMark from '../components/BrandMark';

export default function Auth({ setView, onLoginSuccess }) {
  const [tab, setTab] = useState('login'); // 'login' or 'register'
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccessMsg('');

    if (tab === 'register') {
      if (password.length < 8) {
        setError('Password must be at least 8 characters in length.');
        return;
      }
      if (password !== confirmPassword) {
        setError('Passwords do not match.');
        return;
      }
    }

    setLoading(true);
    try {
      if (tab === 'register') {
        await request('/auth/register', {
          method: 'POST',
          body: { email, password }
        });
        setSuccessMsg('Account registered. Signing you in.');
      }

      // Login to obtain JWT tokens
      const loginRes = await request('/auth/login', {
        method: 'POST',
        body: { email, password }
      });

      if (loginRes.access_token) {
        setToken(loginRes.access_token);
        const me = await request('/auth/me');
        onLoginSuccess(me);
        setView('dashboard');
      }
    } catch (err) {
      setError(err.message || 'Authentication failed. Please verify credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-auth">
      <div className="auth-card">
        <div className="auth-brand">
          <span className="brand-mark">
            <BrandMark size={18} />
          </span>
          RepoRevive
        </div>

        <div className="auth-tabs">
          <button 
            className={`auth-tab-btn ${tab === 'login' ? 'active' : ''}`}
            onClick={() => { setTab('login'); setError(''); setSuccessMsg(''); }}
          >
            Sign in
          </button>
          <button 
            className={`auth-tab-btn ${tab === 'register' ? 'active' : ''}`}
            onClick={() => { setTab('register'); setError(''); setSuccessMsg(''); }}
          >
            Create account
          </button>
        </div>

        <div className="auth-header">
          <h2>{tab === 'login' ? 'Welcome back' : 'Create an account'}</h2>
          <p>
            {tab === 'login' 
              ? 'Sign in to access analyzed repositories and proposals.' 
              : 'Register to discover, diagnose, and recover open-source software.'}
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

        <form onSubmit={handleSubmit} className="auth-form">
          <div className="form-group">
            <label>Email address</label>
            <input 
              type="email" 
              required
              placeholder="developer@example.com"
              value={email}
              onChange={e => setEmail(e.target.value)}
              disabled={loading}
            />
          </div>

          <div className="form-group">
            <label>Password {tab === 'register' ? '(at least 8 characters)' : ''}</label>
            <input 
              type="password" 
              required
              placeholder="••••••••••••"
              value={password}
              onChange={e => setPassword(e.target.value)}
              disabled={loading}
            />
          </div>

          {tab === 'register' && (
            <div className="form-group">
              <label>Confirm password</label>
              <input 
                type="password" 
                required
                placeholder="••••••••••••"
                value={confirmPassword}
                onChange={e => setConfirmPassword(e.target.value)}
                disabled={loading}
              />
            </div>
          )}

          <button type="submit" className="primary-btn submit-auth-btn" disabled={loading}>
            {loading ? 'Working' : (tab === 'login' ? 'Sign in' : 'Create account')}
          </button>
        </form>

        <div className="auth-footer">
          <small>
            Passwords are hashed, sessions use signed expiring tokens, and data access is isolated per account.
          </small>
        </div>
      </div>
    </div>
  );
}
