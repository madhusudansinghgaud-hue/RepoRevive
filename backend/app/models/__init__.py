import uuid
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from sqlalchemy import (
    String, Text, Boolean, Integer, Float, DateTime, ForeignKey, Index, JSON, Enum
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: uuid.uuid4().hex)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    
    repositories: Mapped[List["Repository"]] = relationship("Repository", back_populates="owner", cascade="all, delete-orphan")
    analyses: Mapped[List["AnalysisJob"]] = relationship("AnalysisJob", back_populates="user", cascade="all, delete-orphan")
    proposals: Mapped[List["EnhancementProposal"]] = relationship("EnhancementProposal", back_populates="user", cascade="all, delete-orphan")
    audit_logs: Mapped[List["AuditLog"]] = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")
    sessions: Mapped[List["UserSession"]] = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")

class UserSession(Base):
    __tablename__ = "sessions"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: uuid.uuid4().hex)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    refresh_token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    is_revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    
    user: Mapped["User"] = relationship("User", back_populates="sessions")

class Repository(Base):
    __tablename__ = "repositories"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: uuid.uuid4().hex)
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True) # owner/repo
    url: Mapped[str] = mapped_column(String(512), nullable=False)
    default_branch: Mapped[str] = mapped_column(String(100), default="main", nullable=False)
    sha: Mapped[str] = mapped_column(String(64), nullable=False)
    license: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    pushed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    primary_language: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    stars_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    forks_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    open_issues_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    risk_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    risk_details: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    meta_info: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    
    owner: Mapped["User"] = relationship("User", back_populates="repositories")
    snapshots: Mapped[List["RepositorySnapshot"]] = relationship("RepositorySnapshot", back_populates="repository", cascade="all, delete-orphan")
    analysis_jobs: Mapped[List["AnalysisJob"]] = relationship("AnalysisJob", back_populates="repository", cascade="all, delete-orphan")
    files: Mapped[List["RepositoryFile"]] = relationship("RepositoryFile", back_populates="repository", cascade="all, delete-orphan")
    code_chunks: Mapped[List["CodeChunk"]] = relationship("CodeChunk", back_populates="repository", cascade="all, delete-orphan")
    proposals: Mapped[List["EnhancementProposal"]] = relationship("EnhancementProposal", back_populates="repository", cascade="all, delete-orphan")
    artifacts: Mapped[List["ExportedArtifact"]] = relationship("ExportedArtifact", back_populates="repository", cascade="all, delete-orphan")

class RepositorySnapshot(Base):
    __tablename__ = "repository_snapshots"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: uuid.uuid4().hex)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True)
    commit_sha: Mapped[str] = mapped_column(String(64), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    total_files: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    
    repository: Mapped["Repository"] = relationship("Repository", back_populates="snapshots")

class RepositoryFile(Base):
    __tablename__ = "repository_files"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: uuid.uuid4().hex)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True)
    path: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    language: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    line_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    
    repository: Mapped["Repository"] = relationship("Repository", back_populates="files")
    findings: Mapped[List["Finding"]] = relationship("Finding", back_populates="file", cascade="all, delete-orphan")

class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: uuid.uuid4().hex)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False, index=True) # pending, running, completed, failed
    progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    coverage: Mapped[str] = mapped_column(Text, default="", nullable=False)
    paths: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    languages: Mapped[Dict[str, int]] = mapped_column(JSON, default=dict, nullable=False)
    dependencies: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    repository: Mapped["Repository"] = relationship("Repository", back_populates="analysis_jobs")
    user: Mapped["User"] = relationship("User", back_populates="analyses")
    findings: Mapped[List["Finding"]] = relationship("Finding", back_populates="analysis_job", cascade="all, delete-orphan")

class Finding(Base):
    __tablename__ = "findings"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: uuid.uuid4().hex)
    analysis_job_id: Mapped[str] = mapped_column(String(36), ForeignKey("analysis_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    file_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("repository_files.id", ondelete="SET NULL"), nullable=True)
    path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True, index=True)
    line: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    end_line: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    rule: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, index=True) # critical, high, medium, low, info
    evidence: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    recommendation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    analyzer_name: Mapped[str] = mapped_column(String(50), default="generic", nullable=False)
    is_heuristic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    
    analysis_job: Mapped["AnalysisJob"] = relationship("AnalysisJob", back_populates="findings")
    file: Mapped[Optional["RepositoryFile"]] = relationship("RepositoryFile", back_populates="findings")

class CodeChunk(Base):
    __tablename__ = "code_chunks"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: uuid.uuid4().hex)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True)
    path: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    line: Mapped[int] = mapped_column(Integer, nullable=False)
    end_line: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    chunk_type: Mapped[str] = mapped_column(String(50), default="block", nullable=False) # function, class, block
    chunk_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    embedding_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True) # JSON array of floats for sqlite fallback
    # In pgvector environments, vector column can also be stored or indexed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    
    repository: Mapped["Repository"] = relationship("Repository", back_populates="code_chunks")

class EnhancementProposal(Base):
    __tablename__ = "enhancement_proposals"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: uuid.uuid4().hex)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    path: Mapped[str] = mapped_column(String(512), nullable=False)
    instruction: Mapped[str] = mapped_column(Text, nullable=False)
    old_content: Mapped[str] = mapped_column(Text, default="", nullable=False)
    replacement: Mapped[str] = mapped_column(Text, nullable=False)
    diff: Mapped[str] = mapped_column(Text, default="", nullable=False)
    old_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    patch_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="pending_review", nullable=False, index=True)
    # pending_review, approved, rejected, syntax_checked, regression_running, verified, regression_failed, rolled_back
    ai_provider: Mapped[str] = mapped_column(String(50), default="manual", nullable=False)
    validation_output: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    regression_data: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    
    repository: Mapped["Repository"] = relationship("Repository", back_populates="proposals")
    user: Mapped["User"] = relationship("User", back_populates="proposals")
    reviews: Mapped[List["HumanReview"]] = relationship("HumanReview", back_populates="proposal", cascade="all, delete-orphan")
    validations: Mapped[List["ValidationRun"]] = relationship("ValidationRun", back_populates="proposal", cascade="all, delete-orphan")

class HumanReview(Base):
    __tablename__ = "human_reviews"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: uuid.uuid4().hex)
    proposal_id: Mapped[str] = mapped_column(String(36), ForeignKey("enhancement_proposals.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    action: Mapped[str] = mapped_column(String(20), nullable=False) # approve, reject, revise
    patch_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    feedback: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    
    proposal: Mapped["EnhancementProposal"] = relationship("EnhancementProposal", back_populates="reviews")

class ValidationRun(Base):
    __tablename__ = "validation_runs"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: uuid.uuid4().hex)
    proposal_id: Mapped[str] = mapped_column(String(36), ForeignKey("enhancement_proposals.id", ondelete="CASCADE"), nullable=False, index=True)
    validation_type: Mapped[str] = mapped_column(String(50), nullable=False) # syntax, docker_test, security_scan, compile
    status: Mapped[str] = mapped_column(String(20), nullable=False) # passed, failed, skipped, unavailable
    exit_code: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    logs: Mapped[str] = mapped_column(Text, default="", nullable=False)
    executed_environment: Mapped[str] = mapped_column(String(100), default="isolated_container", nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    
    proposal: Mapped["EnhancementProposal"] = relationship("EnhancementProposal", back_populates="validations")

class ExportedArtifact(Base):
    __tablename__ = "exported_artifacts"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: uuid.uuid4().hex)
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True)
    proposal_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("enhancement_proposals.id", ondelete="SET NULL"), nullable=True)
    artifact_type: Mapped[str] = mapped_column(String(50), nullable=False) # zip, patch, json_report, html_report
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sha256_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    
    repository: Mapped["Repository"] = relationship("Repository", back_populates="artifacts")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: uuid.uuid4().hex)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)
    resource_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    details: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    
    user: Mapped[Optional["User"]] = relationship("User", back_populates="audit_logs")
