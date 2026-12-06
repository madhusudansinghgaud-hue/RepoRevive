import React, { useState, useEffect } from 'react';
import { request, getToken, clearToken } from './api';
import Navbar from './components/Navbar';
import Landing from './pages/Landing';
import Auth from './pages/Auth';
import Dashboard from './pages/Dashboard';
import Discovery from './pages/Discovery';
import RepositoryView from './pages/RepositoryView';
import EnhancementView from './pages/EnhancementView';
import ValidationView from './pages/ValidationView';
import ExportView from './pages/ExportView';
import SettingsView from './pages/SettingsView';
import './style.css';

export default function App() {
  const [currentView, setCurrentView] = useState('landing');
  const [user, setUser] = useState(null);
  const [loadingAuth, setLoadingAuth] = useState(true);
  const [selectedRepo, setSelectedRepo] = useState(null);
  const [currentProposal, setCurrentProposal] = useState(null);
  const [enhancementTarget, setEnhancementTarget] = useState(null);
  const [theme, setTheme] = useState(localStorage.getItem('reporevive_theme') || 'dark');

  // Load active user session on app start
  useEffect(() => {
    const initAuth = async () => {
      const token = getToken();
      if (!token) {
        setLoadingAuth(false);
        return;
      }
      try {
        const me = await request('/auth/me');
        setUser(me);
        // Default to dashboard for logged-in users if on landing
        if (window.location.hash) {
          const hashView = window.location.hash.replace('#', '');
          if (hashView) setCurrentView(hashView);
        } else {
          setCurrentView('dashboard');
        }
      } catch (err) {
        clearToken();
        setUser(null);
      } finally {
        setLoadingAuth(false);
      }
    };
    initAuth();
  }, []);

  // Sync hash routing
  useEffect(() => {
    window.location.hash = currentView;
  }, [currentView]);

  useEffect(() => {
    const handleHashChange = () => {
      const h = window.location.hash.replace('#', '');
      if (h) setCurrentView(h);
    };
    window.addEventListener('hashchange', handleHashChange);
    return () => window.removeEventListener('hashchange', handleHashChange);
  }, []);

  // Theme management
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('reporevive_theme', theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme(prev => (prev === 'dark' ? 'light' : 'dark'));
  };

  const handleLogout = async () => {
    try {
      await request('/auth/logout', { method: 'POST' });
    } catch (e) {
      // Ignore network errors on logout
    }
    clearToken();
    setUser(null);
    setSelectedRepo(null);
    setCurrentProposal(null);
    setCurrentView('landing');
  };

  if (loadingAuth) {
    return (
      <div className="app-splash-screen">
        <div className="spinner"></div>
        <h2>RepoRevive</h2>
        <p>Initializing workspace</p>
      </div>
    );
  }

  return (
    <div className="app-container">
      <Navbar 
        currentView={currentView}
        setView={setCurrentView}
        user={user}
        onLogout={handleLogout}
        theme={theme}
        toggleTheme={toggleTheme}
      />

      <main className="main-content-area">
        {currentView === 'landing' && (
          <Landing setView={setCurrentView} user={user} />
        )}

        {currentView === 'auth' && (
          <Auth 
            setView={setCurrentView} 
            onLoginSuccess={(userData) => setUser(userData)} 
          />
        )}

        {currentView === 'dashboard' && (
          <Dashboard 
            setView={setCurrentView} 
            setSelectedRepo={setSelectedRepo} 
          />
        )}

        {currentView === 'discovery' && (
          <Discovery 
            setView={setCurrentView} 
            setSelectedRepo={setSelectedRepo} 
          />
        )}

        {currentView === 'repository' && (
          <RepositoryView 
            selectedRepo={selectedRepo} 
            setSelectedRepo={setSelectedRepo} 
            setView={setCurrentView}
            setEnhancementTarget={setEnhancementTarget}
          />
        )}

        {currentView === 'enhancement' && (
          <EnhancementView 
            selectedRepo={selectedRepo}
            setView={setCurrentView}
            enhancementTarget={enhancementTarget}
            currentProposal={currentProposal}
            setCurrentProposal={setCurrentProposal}
          />
        )}

        {currentView === 'validation' && (
          <ValidationView 
            selectedRepo={selectedRepo}
            setView={setCurrentView}
            currentProposal={currentProposal}
            setCurrentProposal={setCurrentProposal}
          />
        )}

        {currentView === 'export' && (
          <ExportView 
            selectedRepo={selectedRepo}
            currentProposal={currentProposal}
            setView={setCurrentView}
          />
        )}

        {currentView === 'settings' && (
          <SettingsView 
            theme={theme}
            toggleTheme={toggleTheme}
          />
        )}
      </main>

      <footer className="app-footer">
        <div className="footer-container">
          <div className="footer-identity">
            <strong>RepoRevive</strong>
            <span className="footer-version">v1.0</span>
            <span>Recovery workspace for abandoned code</span>
          </div>
          <div className="footer-links">
            <span>Human approval required</span>
            <span>No host execution</span>
            <span>Immutable snapshots</span>
          </div>
          <p className="footer-credit">
            Interface direction adapted from{' '}
            <a href="https://github.com/heydamir/unslop" target="_blank" rel="noopener noreferrer">
              unslop
            </a>{' '}
            by Damir Sokolovsky (@heydamir), CC BY 4.0.
          </p>
        </div>
      </footer>
    </div>
  );
}
