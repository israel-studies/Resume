"""
Authenticates a shared User account without writing a permanent role.
"""

from backend.app.auth.account_validation import normalize_email
from backend.app.auth.modes import VALID_MODES
from backend.app.auth.passwords import verify_password
from backend.app.commands.base import Command
from backend.app.extensions import db
from backend.app.models.user import User


class InvalidCredentialsError(ValueError):
    pass


class InvalidModeError(ValueError):
    pass


class LoginUserCommand(Command):
    def execute(self, email, password, mode):
        if mode not in VALID_MODES:
            raise InvalidModeError("invalid mode")

        normalized = normalize_email(email)
        user = db.session.query(User).filter_by(email=normalized).first()
        if user is None or not verify_password(user.password_hash, password or ""):
            raise InvalidCredentialsError("invalid credentials")
        return user
