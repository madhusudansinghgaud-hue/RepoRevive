"""Initial schema for RepoRevive normalized relational database

Revision ID: 001_initial_schema
Revises: None
Create Date: 2026-11-28
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    # 1. users
    op.create_table(
        'users',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('email', sa.String(255), unique=True, nullable=False, index=True),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )

    # 2. sessions
    op.create_table(
        'sessions',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('refresh_token_hash', sa.String(64), unique=True, nullable=False, index=True),
        sa.Column('is_revoked', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )

    # 3. repositories
    op.create_table(
        'repositories',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('owner_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('name', sa.String(255), nullable=False, index=True),
        sa.Column('url', sa.String(512), nullable=False),
        sa.Column('default_branch', sa.String(100), nullable=False, server_default='main'),
        sa.Column('sha', sa.String(64), nullable=False),
        sa.Column('license', sa.String(100), nullable=True),
        sa.Column('is_archived', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('pushed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('primary_language', sa.String(100), nullable=True),
        sa.Column('stars_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('forks_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('open_issues_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('risk_score', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('risk_details', sa.JSON(), nullable=False),
        sa.Column('meta_info', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )

    # 4. repository_snapshots
    op.create_table(
        'repository_snapshots',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('repository_id', sa.String(36), sa.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('commit_sha', sa.String(64), nullable=False),
        sa.Column('storage_path', sa.String(512), nullable=False),
        sa.Column('total_files', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_size_bytes', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )

    # 5. repository_files
    op.create_table(
        'repository_files',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('repository_id', sa.String(36), sa.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('path', sa.String(512), nullable=False, index=True),
        sa.Column('language', sa.String(50), nullable=True),
        sa.Column('size_bytes', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('line_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('content_hash', sa.String(64), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )

    # 6. analysis_jobs
    op.create_table(
        'analysis_jobs',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('repository_id', sa.String(36), sa.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('status', sa.String(50), nullable=False, server_default='pending', index=True),
        sa.Column('progress', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('coverage', sa.Text(), nullable=False, server_default=''),
        sa.Column('paths', sa.JSON(), nullable=False),
        sa.Column('languages', sa.JSON(), nullable=False),
        sa.Column('dependencies', sa.JSON(), nullable=False),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    )

    # 7. findings
    op.create_table(
        'findings',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('analysis_job_id', sa.String(36), sa.ForeignKey('analysis_jobs.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('file_id', sa.String(36), sa.ForeignKey('repository_files.id', ondelete='SET NULL'), nullable=True),
        sa.Column('path', sa.String(512), nullable=True, index=True),
        sa.Column('line', sa.Integer(), nullable=True),
        sa.Column('end_line', sa.Integer(), nullable=True),
        sa.Column('rule', sa.String(100), nullable=False, index=True),
        sa.Column('severity', sa.String(20), nullable=False, index=True),
        sa.Column('evidence', sa.Text(), nullable=False),
        sa.Column('explanation', sa.Text(), nullable=False, server_default=''),
        sa.Column('recommendation', sa.Text(), nullable=False, server_default=''),
        sa.Column('analyzer_name', sa.String(50), nullable=False, server_default='generic'),
        sa.Column('is_heuristic', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )

    # 8. code_chunks
    op.create_table(
        'code_chunks',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('repository_id', sa.String(36), sa.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('path', sa.String(512), nullable=False, index=True),
        sa.Column('line', sa.Integer(), nullable=False),
        sa.Column('end_line', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('chunk_type', sa.String(50), nullable=False, server_default='block'),
        sa.Column('chunk_name', sa.String(255), nullable=True),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('model', sa.String(100), nullable=False),
        sa.Column('embedding_json', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )

    # 9. enhancement_proposals
    op.create_table(
        'enhancement_proposals',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('repository_id', sa.String(36), sa.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('path', sa.String(512), nullable=False),
        sa.Column('instruction', sa.Text(), nullable=False),
        sa.Column('old_content', sa.Text(), nullable=False, server_default=''),
        sa.Column('replacement', sa.Text(), nullable=False),
        sa.Column('diff', sa.Text(), nullable=False, server_default=''),
        sa.Column('old_hash', sa.String(64), nullable=False),
        sa.Column('patch_hash', sa.String(64), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='pending_review', index=True),
        sa.Column('ai_provider', sa.String(50), nullable=False, server_default='manual'),
        sa.Column('validation_output', sa.Text(), nullable=True),
        sa.Column('regression_data', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )

    # 10. human_reviews
    op.create_table(
        'human_reviews',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('proposal_id', sa.String(36), sa.ForeignKey('enhancement_proposals.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('reviewer_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('action', sa.String(20), nullable=False),
        sa.Column('patch_hash', sa.String(64), nullable=False),
        sa.Column('feedback', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )

    # 11. validation_runs
    op.create_table(
        'validation_runs',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('proposal_id', sa.String(36), sa.ForeignKey('enhancement_proposals.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('validation_type', sa.String(50), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('exit_code', sa.Integer(), nullable=True),
        sa.Column('logs', sa.Text(), nullable=False, server_default=''),
        sa.Column('executed_environment', sa.String(100), nullable=False, server_default='isolated_container'),
        sa.Column('duration_seconds', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )

    # 12. exported_artifacts
    op.create_table(
        'exported_artifacts',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('repository_id', sa.String(36), sa.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('proposal_id', sa.String(36), sa.ForeignKey('enhancement_proposals.id', ondelete='SET NULL'), nullable=True),
        sa.Column('artifact_type', sa.String(50), nullable=False),
        sa.Column('filename', sa.String(255), nullable=False),
        sa.Column('storage_path', sa.String(512), nullable=False),
        sa.Column('size_bytes', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('sha256_checksum', sa.String(64), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )

    # 13. audit_logs
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True),
        sa.Column('action', sa.String(100), nullable=False, index=True),
        sa.Column('resource_type', sa.String(50), nullable=False),
        sa.Column('resource_id', sa.String(36), nullable=True),
        sa.Column('details', sa.JSON(), nullable=False),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )

def downgrade() -> None:
    op.drop_table('audit_logs')
    op.drop_table('exported_artifacts')
    op.drop_table('validation_runs')
    op.drop_table('human_reviews')
    op.drop_table('enhancement_proposals')
    op.drop_table('code_chunks')
    op.drop_table('findings')
    op.drop_table('analysis_jobs')
    op.drop_table('repository_files')
    op.drop_table('repository_snapshots')
    op.drop_table('repositories')
    op.drop_table('sessions')
    op.drop_table('users')
