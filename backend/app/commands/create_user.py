from backend.app.auth.passwords import hash_password
from backend.app.commands.base import Command
from backend.app.events.store import append_event
from backend.app.extensions import db
from backend.app.models.user import VALID_ROLES, User


class CreateUserCommand(Command):
    def execute(self, email, password, role):
        if role not in VALID_ROLES:
            raise ValueError("invalid role")
        if db.session.query(User).filter_by(email=email).first() is not None:
            raise ValueError("email already exists")

        user = User(
            email=email,
            password_hash=hash_password(password),
            role=role,
        )
        db.session.add(user)
        db.session.flush()

        append_event(
            event_type="UserRegistered",
            aggregate_type="User",
            aggregate_id=user.id,
            payload={"email": user.email, "role": user.role},
        )
        db.session.commit()
        return user
