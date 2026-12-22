"""Create an application account using an operator-controlled database connection."""

import argparse
import asyncio
import getpass
import os

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from src.database.models import User
from src.database.session import (
    dispose_database,
    get_session_factory,
    hash_password,
    init_db,
)
from src.models.auth_schemas import UserRegisterRequest
from src.models.rbac import UserRole


async def provision(email: str, name: str, password: str, role: UserRole) -> str:
    try:
        payload = UserRegisterRequest(email=email, full_name=name, password=password)
    except ValidationError:
        raise ValueError("Invalid email, name or password") from None
    if len(password) < 12:
        raise ValueError("Password must contain at least 12 characters")
    await init_db()
    try:
        async with get_session_factory()() as db:
            normalized = payload.email.lower().strip()
            existing = await db.scalar(select(User).where(User.email == normalized))
            if existing:
                if existing.role != role.value or not existing.is_active:
                    raise ValueError(
                        "Existing account has a different role or is inactive"
                    )
                return "Account already exists; credentials unchanged."
            user = User(
                email=normalized,
                full_name=payload.full_name,
                hashed_password=await asyncio.to_thread(hash_password, password),
                role=role.value,
                is_active=True,
            )
            db.add(user)
            try:
                await db.commit()
            except IntegrityError as exc:
                await db.rollback()
                raise ValueError(
                    "Account creation conflicted; check existing account"
                ) from exc
            return "Account created."
    finally:
        await dispose_database()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument(
        "--role", choices=[role.value for role in UserRole], default="Admin"
    )
    args = parser.parse_args()
    password = os.environ.get("TEXT2SQL_PROVISION_PASSWORD")
    if password is None:
        password = getpass.getpass("Password: ")
        if password != getpass.getpass("Confirm password: "):
            parser.error("Passwords do not match")
    try:
        print(
            asyncio.run(provision(args.email, args.name, password, UserRole(args.role)))
        )
    except ValueError as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
