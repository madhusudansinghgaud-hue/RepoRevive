import React, { useState, useEffect } from 'react';
import {
  AlertTriangle,
  BrainCircuit,
  Check,
  CheckCircle2,
  Cpu,
  Moon,
  Sun
} from 'lucide-react';
import { request } from '../api';

export default function SettingsView({ theme, toggleTheme }) {
  const [settingsData, setSettingsData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  
  const [aiProvider, setAiProvider] = useState('openai');
  const [openaiKey, setOpenaiKey] = useState('');
  const [geminiKey, setGeminiKey] = useState('');
  const [ollamaUrl, setOllamaUrl] = useState('http://localhost:11434');
  const [embeddingModel, setEmbeddingModel] = useState('sentence-transformers/all-MiniLM-L6-v2');

  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  const fetchSettings = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await request('/settings');
      setSettingsData(data);
      setAiProvider(data.ai_provider_active || 'openai');
      setOllamaUrl(data.ollama_url || 'http://localhost:11434');
      setEmbeddingModel(data.embedding_model || 'sentence-transformers/all-MiniLM-L6-v2');
    } catch (err) {
      setError(err.message || 'Failed to load system settings.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSettings();
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    setSuccessMsg('');
    try {
      await request('/settings', {
        method: 'POST',
        body: {
          ai_provider: aiProvider,
          openai_api_key: openaiKey || null,
          gemini_api_key: geminiKey || null,
          ollama_url: ollamaUrl,
          embedding_model: embeddingModel
        }
      });
      setSuccessMsg('Settings saved.');
      fetchSettings();
    } catch (err) {
      setError(err.message || 'Failed to save settings.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="page-loading-state">
        <div className="spinner"></div>
        <p>Loading configuration</p>
      </div>
    );
  }

  return (
    <div className="page-settings">
      <div className="page-header">
        <h1>Settings</h1>
        <p className="subtitle">
          Configure model providers, embedding backends, and the sandbox environment.
        </p>
      </div>

      {error && <div className="alert-box alert-error">{error}</div>}
      {successMsg && (
        <div className="alert-box alert-success">
          <CheckCircle2 className="alert-icon" />
          <span>{successMsg}</span>
        </div>
      )}

      <div className="settings-grid">
        {/* Left Column: Form Settings */}
        <form onSubmit={handleSave} className="settings-main-form">
          {/* AI Providers Section */}
          <div className="settings-card">
            <h3>
              <Cpu size={16} />
              Model providers
            </h3>
            <p className="sub-text">
              Generative keys are optional. Deterministic analysis works without any provider configured.
            </p>

            <div className="form-group">
              <label>Default provider</label>
              <select value={aiProvider} onChange={e => setAiProvider(e.target.value)}>
                <option value="openai">OpenAI (GPT-4o-mini / GPT-4o)</option>
                <option value="gemini">Google Gemini (3.5 Flash Lite)</option>
                <option value="ollama">Ollama (local offline model)</option>
                <option value="deterministic_offline">Deterministic / manual only (offline)</option>
              </select>
            </div>

            <div className="form-group">
              <label>
                OpenAI API key
                {settingsData?.openai_configured && (
                  <span className="configured-pill"><Check size={10} /> Configured</span>
                )}
              </label>
              <input
                type="password"
                placeholder={settingsData?.openai_configured ? '••••••••••••••••••••' : 'sk-...'}
                value={openaiKey}
                onChange={e => setOpenaiKey(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label>
                Google Gemini API key
                {settingsData?.gemini_configured && (
                  <span className="configured-pill"><Check size={10} /> Configured</span>
                )}
              </label>
              <input
                type="password"
                placeholder={settingsData?.gemini_configured ? '••••••••••••••••••••' : 'AIzaSy...'}
                value={geminiKey}
                onChange={e => setGeminiKey(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label>Ollama base URL</label>
              <input
                type="text"
                placeholder="http://localhost:11434"
                value={ollamaUrl}
                onChange={e => setOllamaUrl(e.target.value)}
              />
            </div>
          </div>

          {/* Embeddings & RAG */}
          <div className="settings-card">
            <h3>
              <BrainCircuit size={16} />
              Semantic retrieval
            </h3>
            <p className="sub-text">
              Choose dense transformer embeddings or deterministic token hashing for offline use.
            </p>

            <div className="form-group">
              <label>Embedding model</label>
              <select value={embeddingModel} onChange={e => setEmbeddingModel(e.target.value)}>
                <option value="sentence-transformers/all-MiniLM-L6-v2">
                  sentence-transformers/all-MiniLM-L6-v2 (384-dim dense semantic)
                </option>
                <option value="hash-384">
                  hash-384 (offline token hash, no model download)
                </option>
              </select>
            </div>
          </div>

          <button type="submit" className="primary-btn save-settings-btn" disabled={saving}>
            {saving ? 'Saving' : 'Save configuration'}
          </button>
        </form>

        {/* Right Column: System Status Info */}
        <div className="settings-sidebar">
          <div className="settings-card info-card">
            <h3>Infrastructure</h3>
            
            <div className="status-item">
              <span className="status-label">Environment</span>
              <span className="status-val">{settingsData?.environment?.toUpperCase()}</span>
            </div>

            <div className="status-item">
              <span className="status-label">Docker sandbox</span>
              <span className={`status-val ${settingsData?.docker_available ? 'color-ok' : 'color-warn'}`}>
                {settingsData?.docker_available ? <><Check size={11} /> Ready</> : <><AlertTriangle size={11} /> Not detected</>}
              </span>
            </div>

            <div className="status-item">
              <span className="status-label">GitHub token</span>
              <span className={`status-val ${settingsData?.github_token_configured ? 'color-ok' : 'color-warn'}`}>
                {settingsData?.github_token_configured ? <><Check size={11} /> Authenticated</> : 'Public rate limits (60/hr)'}
              </span>
            </div>

            <div className="status-item">
              <span className="status-label">Embedding dimensions</span>
              <span className="status-val">{settingsData?.embedding_dimension || 384} dims</span>
            </div>

            <div className="status-item">
              <span className="status-label">Version</span>
              <span className="status-val">RepoRevive v{settingsData?.version}</span>
            </div>
          </div>

          <div className="settings-card info-card">
            <h3>Appearance</h3>
            <p className="sub-text">Switch between the dark and light interface.</p>
            <button className="secondary-btn theme-switch-btn" onClick={toggleTheme}>
              {theme === 'dark' ? <Sun size={14} /> : <Moon size={14} />}
              Switch to {theme === 'dark' ? 'light theme' : 'dark theme'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
