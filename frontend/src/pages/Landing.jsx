import React from 'react';
import {
  ArrowRight,
  CheckCircle2,
  Container,
  FileCode2,
  FileDiff,
  Fingerprint,
  GitBranch,
  Lock,
  Network,
  Package,
  ScanSearch,
  ShieldCheck
} from 'lucide-react';

export default function Landing({ setView, user }) {
  const steps = [
    {
      title: 'Discovery and ingestion',
      desc: 'Scan GitHub by activity or submit a repository URL. RepoRevive records an immutable snapshot at an exact commit SHA.'
    },
    {
      title: 'Multi-language diagnosis',
      desc: 'Python AST parsing and language analyzers report syntax faults, security issues, dead code, and unpinned dependencies.'
    },
    {
      title: 'Assisted modernization',
      desc: 'A focused patch is proposed with hybrid retrieval. The developer reviews the diff and decides before anything runs.'
    },
    {
      title: 'Sandbox validation and export',
      desc: 'Baseline and patched test suites run in a non-root, network-disabled container. Export stays locked until verification passes.'
    }
  ];

  const features = [
    {
      icon: ScanSearch,
      title: 'Discovery and risk scoring',
      desc: 'Search GitHub by activity, or import a URL. A 0–100 maintenance score combines push recency, archive state, issue backlog, and license clarity.'
    },
    {
      icon: ShieldCheck,
      title: 'Multi-language analysis',
      desc: 'Compiler-grade Python AST parsing plus analyzers for JS/TS, Java, Go, Rust, C/C++, PHP, and Ruby. Finds syntax faults, unsafe calls, dead code, and unpinned dependencies.'
    },
    {
      icon: Network,
      title: 'Hybrid code retrieval',
      desc: 'Dense embeddings and keyword matching are fused with reciprocal rank fusion, so a proposal receives nearby code without losing exact identifiers. Imported code is treated as untrusted input.'
    },
    {
      icon: FileDiff,
      title: 'Human-assisted patches',
      desc: 'Side-by-side and unified diffs, patch-hash approval, revision notes, and rollback. No proposal moves forward without a developer decision.'
    },
    {
      icon: Container,
      title: 'Disposable sandboxes',
      desc: 'Regression suites run in a non-root, read-only container with networking disabled and strict CPU and memory limits. Imported code never executes on the host.'
    },
    {
      icon: Package,
      title: 'License-aware export',
      desc: 'Git patches, revived repository archives, and JSON or HTML audit reports carry the original license and commit attribution.'
    }
  ];

  return (
    <div className="page-landing">
      <section className="hero-section">
        <div className="hero-copy">
          <p className="eyebrow">
            <span className="dot dot-accent" />
            Repository recovery workspace
          </p>
          <h1 className="hero-title">Bring abandoned repositories back to a working state.</h1>
          <p className="hero-subtitle">
            RepoRevive finds dormant GitHub projects, diagnoses them with compiler-grade static
            analysis, and proposes focused patches for human review. Every change is proven in a
            disposable sandbox before export.
          </p>

          <div className="hero-cta-group">
            {user ? (
              <button className="primary-btn hero-btn" onClick={() => setView('dashboard')}>
                Open dashboard
                <ArrowRight size={16} />
              </button>
            ) : (
              <button className="primary-btn hero-btn" onClick={() => setView('auth')}>
                Start a recovery run
                <ArrowRight size={16} />
              </button>
            )}
            <button className="secondary-btn hero-btn" onClick={() => setView('discovery')}>
              Browse repositories
            </button>
          </div>

          <div className="hero-facts">
            <span className="hero-fact">
              <CheckCircle2 size={14} />
              Human approval required
            </span>
            <span className="hero-fact">
              <Lock size={14} />
              No host execution
            </span>
            <span className="hero-fact">
              <GitBranch size={14} />
              Immutable commit snapshots
            </span>
          </div>
        </div>

        <div className="hero-visual">
          <div className="console" aria-label="Example recovery run">
            <div className="console-top">
              <span className="console-label">
                <span className="dot dot-accent" />
                Recovery run
              </span>
              <span className="console-meta">
                snapshot <code>4c1e8d2</code>
              </span>
            </div>

            <div className="console-repo">
              <div>
                <div className="console-repo-name">pjhyett/vjot</div>
                <div className="console-repo-meta">Ruby · lib/vjot.rb</div>
              </div>
              <span className="risk-chip risk-high">
                <span className="risk-dot" />
                72 / 100
              </span>
            </div>

            <div className="console-diff">
              <div className="console-file">
                <FileCode2 size={13} />
                lib/vjot.rb
                <span>+1 −1</span>
              </div>
              <pre>
                <span className="console-line">  def parse(input)</span>
                <span className="console-line console-line-del">
                  -   YAML.load(input)
                </span>
                <span className="console-line console-line-add">
                  +   YAML.safe_load(input, permitted_classes: [Symbol], aliases: true)
                </span>
                <span className="console-line">  end</span>
              </pre>
            </div>

            <div className="console-checks">
              <span className="check-row">
                <CheckCircle2 size={14} />
                Syntax passed
              </span>
              <span className="check-row">
                <CheckCircle2 size={14} />
                Regression verified
                <span className="muted">0 failures</span>
              </span>
              <span className="check-row">
                <Fingerprint size={14} />
                Patch hash <code>7f3c1a9e</code>
              </span>
            </div>
          </div>
          <p className="console-caption">
            Export unlocks only after the review and the sandbox run both pass.
          </p>
        </div>
      </section>

      <div className="section-title-wrap">
        <h2>How a recovery run works</h2>
        <p>A four-stage workflow with human approval at the center.</p>
      </div>

      <div className="workflow-steps-grid">
        {steps.map((step, index) => (
          <div key={step.title} className="workflow-step-card">
            <div className="step-number">0{index + 1}</div>
            <h3>{step.title}</h3>
            <p>{step.desc}</p>
          </div>
        ))}
      </div>

      <div className="section-title-wrap" style={{ marginTop: '64px' }}>
        <h2>Capabilities</h2>
        <p>The parts of the recovery workflow that carry the most weight.</p>
      </div>

      <div className="features-grid">
        {features.map(feature => {
          const Icon = feature.icon;
          return (
            <div key={feature.title} className="feature-row">
              <span className="feature-icon">
                <Icon size={18} />
              </span>
              <div>
                <h3>{feature.title}</h3>
                <p>{feature.desc}</p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
