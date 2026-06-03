from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_auth_service, get_current_user
from app.models.user import User
from app.schemas.auth_schema import AuthResponse, LoginRequest, RegisterRequest, UserRead
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


def _payload(model):
    if hasattr(model, "model_dump"):
        return model.model_dump()
    return model.dict()


@router.get("/me", response_model=UserRead)
def me(current_user: User = Depends(get_current_user)):
    return AuthService.user_read(current_user)


@router.post("/register", response_model=AuthResponse)
def register(payload: RegisterRequest, service: AuthService = Depends(get_auth_service)):
    return service.register(_payload(payload))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, service: AuthService = Depends(get_auth_service)):
    return service.login(_payload(payload))


@router.post("/logout")
def logout():
    return {"status": "ok"}


@router.post("/refresh-token")
def refresh_token(current_user: User = Depends(get_current_user), service: AuthService = Depends(get_auth_service)):
    return service._auth_response(current_user)
