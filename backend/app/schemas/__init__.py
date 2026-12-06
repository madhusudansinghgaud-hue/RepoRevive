from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, EmailStr, Field, ConfigDict

# --- Auth Schemas ---
class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)

class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., max_length=128)

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int

class RefreshTokenRequest(BaseModel):
    refresh_token: str

class UserResponse(BaseModel):
    id: str
    email: str
    is_active: bool
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

# --- Repository & Discovery Schemas ---
class RepositoryImport(BaseModel):
    url: str

class DiscoveryQuery(BaseModel):
    q: str = "stars:>5"
    language: Optional[str] = ""
    sort: str = "updated"
    order: str = "asc"
    page: int = 1
    per_page: int = 20

class RepositoryDiscoveryItem(BaseModel):
    name: str
    url: str
    archived: bool
    pushed_at: Optional[str] = None
    language: Optional[str] = None
    stars: int = 0
    forks: int = 0
    description: Optional[str] = None
    risk: Dict[str, Any]

class RepositoryResponse(BaseModel):
    id: str
    owner_id: str
    name: str
    url: str
    default_branch: Optional[str] = None
    sha: str
    license: Optional[str] = None
    is_archived: bool
    pushed_at: Optional[datetime] = None
    primary_language: Optional[str] = None
    stars_count: int
    forks_count: int
    open_issues_count: int
    description: Optional[str] = None
    risk_score: int
    risk_details: Dict[str, Any]
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

# --- Analysis & Findings Schemas ---
class FindingSchema(BaseModel):
    path: Optional[str] = None
    line: Optional[int] = None
    end_line: Optional[int] = None
    rule: str
    severity: str
    evidence: str
    explanation: Optional[str] = ""
    recommendation: Optional[str] = ""
    analyzer_name: str = "generic"
    is_heuristic: bool = False

class AnalysisResponse(BaseModel):
    id: str
    repository_id: str
    status: str
    progress: int
    coverage: str
    paths: List[str]
    languages: Dict[str, int]
    dependencies: Dict[str, Any]
    findings: List[FindingSchema]
    created_at: datetime
    completed_at: Optional[datetime] = None

# --- Proposal, Review & Validation Schemas ---
class ProposalCreate(BaseModel):
    repository_id: str
    path: str
    instruction: str = "Improve maintainability, security, and fix issues without changing behavior"
    replacement: Optional[str] = None
    ai_provider: Optional[str] = None

class ProposalResponse(BaseModel):
    id: str
    repository_id: str
    user_id: str
    path: str
    instruction: str
    old_content: str
    replacement: str
    diff: str
    old_hash: str
    patch_hash: str
    status: str
    ai_provider: str
    validation_output: Optional[str] = None
    regression_data: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class ReviewRequest(BaseModel):
    approve: bool
    patch_hash: str
    feedback: Optional[str] = None

class RollbackRequest(BaseModel):
    reason: Optional[str] = "User requested rollback"

class ManualVerificationRequest(BaseModel):
    # Explicit human acknowledgement that automated regression could not run.
    acknowledge: bool
    reason: Optional[str] = None

# --- Job Schemas ---
class JobResponse(BaseModel):
    id: str
    repository_id: str
    status: str
    progress: int
    created_at: datetime
    error: Optional[str] = None

class JobStatusResponse(JobResponse):
    pass

# --- Dashboard & Settings Schemas ---
class DashboardStats(BaseModel):
    total_repositories: int
    total_findings: int
    approved_enhancements: int
    average_risk_score: float
    recent_activity: List[Dict[str, Any]]
    repositories: List[RepositoryResponse]

class SettingsUpdate(BaseModel):
    ai_provider: Optional[str] = None
    openai_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None
    ollama_url: Optional[str] = None
    embedding_model: Optional[str] = None
