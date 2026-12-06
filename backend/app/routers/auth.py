import hashlib
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import User, UserSession, AuditLog
from app.schemas import UserRegister, UserLogin, TokenResponse, RefreshTokenRequest, UserResponse
from app.auth import hash_password, verify_password, create_access_token, create_refresh_token, get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(body: UserRegister, db: AsyncSession = Depends(get_db)):
    email_clean = body.email.strip().lower()
    existing = await db.execute(select(User).where(User.email == email_clean))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address is already registered."
        )

    user = User(
        email=email_clean,
        password_hash=hash_password(body.password)
    )
    db.add(user)
    await db.flush()

    audit = AuditLog(
        user_id=user.id,
        action="user_registered",
        resource_type="user",
        resource_id=user.id,
        details={"email": email_clean}
    )
    db.add(audit)
    await db.commit()
    await db.refresh(user)
    return user

@router.post("/login", response_model=TokenResponse)
async def login(body: UserLogin, db: AsyncSession = Depends(get_db)):
    email_clean = body.email.strip().lower()
    result = await db.execute(select(User).where(User.email == email_clean))
    user = result.scalar_one_or_none()

    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled."
        )

    access_token = create_access_token(data={"sub": user.id, "email": user.email})
    raw_refresh, token_hash, expires_at = create_refresh_token(user.id)

    session = UserSession(
        user_id=user.id,
        refresh_token_hash=token_hash,
        expires_at=expires_at
    )
    db.add(session)

    audit = AuditLog(
        user_id=user.id,
        action="user_logged_in",
        resource_type="user",
        resource_id=user.id,
        details={"email": email_clean}
    )
    db.add(audit)
    await db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=7200
    )

@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(body: RefreshTokenRequest, db: AsyncSession = Depends(get_db)):
    token_hash = hashlib.sha256(body.refresh_token.encode()).hexdigest()
    stmt = select(UserSession).where(
        UserSession.refresh_token_hash == token_hash,
        UserSession.is_revoked == False
    )
    result = await db.execute(stmt)
    session = result.scalar_one_or_none()

    if not session or session.expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token."
        )

    # Invalidate old refresh token (rotation)
    session.is_revoked = True

    # Issue new pair
    user_res = await db.execute(select(User).where(User.id == session.user_id))
    user = user_res.scalar_one()

    new_access = create_access_token(data={"sub": user.id, "email": user.email})
    new_raw_refresh, new_token_hash, new_expires = create_refresh_token(user.id)

    new_session = UserSession(
        user_id=user.id,
        refresh_token_hash=new_token_hash,
        expires_at=new_expires
    )
    db.add(new_session)
    await db.commit()

    return TokenResponse(
        access_token=new_access,
        refresh_token=new_raw_refresh,
        expires_in=7200
    )

@router.post("/logout")
async def logout(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Revoke all active sessions for current user
    await db.execute(
        update(UserSession)
        .where(UserSession.user_id == current_user.id)
        .values(is_revoked=True)
    )
    await db.commit()
    return {"message": "Successfully logged out from all active sessions."}

@router.get("/me", response_model=UserResponse)
async def me(current_user: User = Depends(get_current_user)):
    return current_user
