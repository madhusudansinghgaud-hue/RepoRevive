import React from 'react';
import { LogOut, Moon, Sun, User } from 'lucide-react';
import BrandMark from './BrandMark';

export default function Navbar({ currentView, setView, user, onLogout, theme, toggleTheme }) {
  const navItems = [
    { id: 'landing', label: 'Overview' },
    { id: 'dashboard', label: 'Dashboard', auth: true },
    { id: 'discovery', label: 'Discovery', auth: true },
    { id: 'repository', label: 'Analysis', auth: true },
    { id: 'enhancement', label: 'Enhancement', auth: true },
    { id: 'validation', label: 'Validation', auth: true },
    { id: 'export', label: 'Export', auth: true },
    { id: 'settings', label: 'Settings', auth: true }
  ];

  return (
    <nav className="navbar">
      <div className="navbar-container">
        <button
          className="navbar-brand"
          onClick={() => setView('landing')}
          aria-label="RepoRevive overview"
        >
          <span className="brand-mark">
            <BrandMark size={18} />
          </span>
          <span className="brand-name">RepoRevive</span>
          <span className="brand-badge">v1.0</span>
        </button>

        <div className="navbar-links">
          {navItems.map(item => {
            if (item.auth && !user) return null;
            return (
              <button
                key={item.id}
                className={`nav-button ${currentView === item.id ? 'active' : ''}`}
                onClick={() => setView(item.id)}
              >
                {item.label}
              </button>
            );
          })}
        </div>

        <div className="navbar-actions">
          <button
            className="theme-toggle-btn"
            onClick={toggleTheme}
            title={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
            aria-label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
          >
            {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
          </button>

          {user ? (
            <div className="user-profile">
              <span className="user-email" title={user.email}>
                <User size={13} />
                {user.email.split('@')[0]}
              </span>
              <button className="logout-button" onClick={onLogout}>
                <LogOut size={13} />
                Log out
              </button>
            </div>
          ) : (
            <button className="login-nav-button" onClick={() => setView('auth')}>
              Sign in
            </button>
          )}
        </div>
      </div>
    </nav>
  );
}
