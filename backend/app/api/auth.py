from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.database.session import get_db
from app.models.models import AuditLog, PasswordResetToken, User, UserSession
from app.schemas.schemas import (
    LoginRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .options(joinedload(User.role))
        .filter(User.email == payload.email.lower())
        .first()
    )
    client_ip = request.client.host if request.client else "127.0.0.1"
    user_agent = request.headers.get("user-agent", "")[:250]

    if not user or not verify_password(payload.password, user.password_hash):
        db.add(
            AuditLog(
                actor_email=payload.email.lower(),
                action="LOGIN_FAILED",
                entity_type="auth",
                details={"reason": "invalid_credentials"},
                ip_address=client_ip,
            )
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled.")

    token, jti, expires_at = create_access_token(
        subject=user.email,
        user_id=user.id,
        role=user.role.name,
    )
    user.last_login_at = datetime.now(timezone.utc)
    db.add(
        UserSession(
            user_id=user.id,
            jti=jti,
            ip_address=client_ip,
            user_agent=user_agent,
            expires_at=expires_at,
        )
    )
    db.add(
        AuditLog(
            user_id=user.id,
            actor_email=user.email,
            action="LOGIN_SUCCESS",
            entity_type="user_session",
            entity_id=jti,
            details={"role": user.role.name},
            ip_address=client_ip,
        )
    )
    db.commit()

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_at": expires_at.isoformat(),
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "organization": user.organization,
            "role": user.role.name,
            "is_active": user.is_active,
            "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
        },
    }


@router.post("/logout")
def logout(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    jti = getattr(request.state, "session_jti", None)
    if jti:
        session_row = db.query(UserSession).filter(UserSession.jti == jti).first()
        if session_row:
            session_row.is_revoked = True
    db.add(
        AuditLog(
            user_id=current_user.id,
            actor_email=current_user.email,
            action="LOGOUT",
            entity_type="user_session",
            entity_id=str(jti or ""),
            ip_address=request.client.host if request.client else "127.0.0.1",
        )
    )
    db.commit()
    return {"status": "logged_out"}


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "organization": current_user.organization,
        "role": current_user.role.name,
        "is_active": current_user.is_active,
        "last_login_at": current_user.last_login_at.isoformat() if current_user.last_login_at else None,
    }


@router.post("/password-reset/request")
def request_password_reset(payload: PasswordResetRequest, request: Request, db: Session = Depends(get_db)):
    """Generate a single-use password reset token and record audit trail without leaking existence."""
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if user:
        raw_token = secrets.token_urlsafe(24)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=token_hash,
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
            )
        )
        db.add(
            AuditLog(
                user_id=user.id,
                actor_email=user.email,
                action="PASSWORD_RESET_REQUESTED",
                entity_type="user",
                entity_id=str(user.id),
                ip_address=request.client.host if request.client else "127.0.0.1",
            )
        )
        db.commit()
        # In development mode only, return reset hint for testing; production would dispatch via SMTP
        from app.core.config import get_settings

        if get_settings().app_env == "development":
            return {
                "status": "reset_token_generated",
                "message": "Password reset instructions generated.",
                "dev_reset_token": raw_token,
            }
    return {
        "status": "accepted",
        "message": "If an account exists for that email, reset instructions have been issued.",
    }


@router.post("/password-reset/confirm")
def confirm_password_reset(payload: PasswordResetConfirm, request: Request, db: Session = Depends(get_db)):
    token_hash = hashlib.sha256(payload.token.encode("utf-8")).hexdigest()
    prt = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token_hash == token_hash, PasswordResetToken.used.is_(False))
        .first()
    )
    if not prt or prt.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Invalid or expired password reset token.")

    user = db.query(User).filter(User.id == prt.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    user.password_hash = hash_password(payload.new_password)
    prt.used = True
    # Revoke active sessions after password change
    db.query(UserSession).filter(UserSession.user_id == user.id).update({"is_revoked": True})
    db.add(
        AuditLog(
            user_id=user.id,
            actor_email=user.email,
            action="PASSWORD_RESET_COMPLETED",
            entity_type="user",
            entity_id=str(user.id),
            ip_address=request.client.host if request.client else "127.0.0.1",
        )
    )
    db.commit()
    return {"status": "password_updated"}

