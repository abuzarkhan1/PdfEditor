from __future__ import annotations

from typing import Dict
from uuid import uuid4

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings
from app.core.exceptions import AppError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.repositories.user_repository import UserRepository


LOCAL_USER_EMAIL = "local@example.invalid"


class AuthService:
    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.users = UserRepository(db)

    def register(self, payload: Dict) -> Dict:
        email = payload["email"].lower()
        if self.users.get_by_email(email):
            raise AppError("EMAIL_ALREADY_EXISTS", "An account already exists for this email.", "permission_error", 409)

        user = self.users.create(
            User(
                id=str(uuid4()),
                name=payload["name"],
                email=email,
                password_hash=hash_password(payload["password"]),
                role="editor",
            )
        )
        return self._auth_response(user)

    def login(self, payload: Dict) -> Dict:
        user = self.users.get_by_email(payload["email"].lower())
        if not user or not verify_password(payload["password"], user.password_hash):
            raise AppError("INVALID_CREDENTIALS", "Email or password is incorrect.", "permission_error", 401)
        return self._auth_response(user)

    def ensure_local_user(self) -> User:
        user = self.users.get_by_email(LOCAL_USER_EMAIL)
        if user:
            return user
        try:
            return self.users.create(
                User(
                    id="local-user",
                    name="Local User",
                    email=LOCAL_USER_EMAIL,
                    password_hash=hash_password(str(uuid4())),
                    role="editor",
                )
            )
        except IntegrityError:
            self.db.rollback()
            user = self.users.get_by_email(LOCAL_USER_EMAIL)
            if user:
                return user
            raise

    def _auth_response(self, user: User) -> Dict:
        return {
            "access_token": create_access_token(user.id, self.settings.jwt_secret_key, self.settings.access_token_expire_minutes),
            "token_type": "bearer",
            "user": self.user_read(user),
        }

    @staticmethod
    def user_read(user: User) -> Dict:
        return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}
