"""
Creates a shared User account and records a UserRegistered event.
"""

from backend.app.model.auth.account_validation_model import validate_registration
from backend.app.model.auth.password_hashing_model import hash_password
from backend.app.model.commands.command_base_model import Command
from backend.app.model.events.domain_event_store_model import append_event
from backend.app.extensions import db
from backend.app.model.entities.user_model import User


class CreateUserCommand(Command):
    def execute(self, email, password):
        email = validate_registration(email, password)
        if db.session.query(User).filter_by(email=email).first() is not None:
            raise ValueError("email already exists")

        user = User(
            email=email,
            password_hash=hash_password(password),
        )
        db.session.add(user)
        db.session.flush()

        append_event(
            event_type="UserRegistered",
            aggregate_type="User",
            aggregate_id=user.id,
            payload={"email": user.email},
        )
        db.session.commit()
        return user
