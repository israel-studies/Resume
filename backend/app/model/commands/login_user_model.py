"""
Authenticates a shared User account without writing a permanent role.
"""

from backend.app.model.auth.account_validation_model import normalize_email
from backend.app.model.auth.session_modes_model import VALID_MODES
from backend.app.model.auth.password_hashing_model import verify_password
from backend.app.model.commands.command_base_model import Command
from backend.app.extensions import db
from backend.app.model.entities.user_model import User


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
