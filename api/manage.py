#!/usr/bin/env python
import argparse
import asyncio
import getpass
import sys
from psycopg import AsyncConnection

from app.auth.utils import hash_password
from app.core.config import settings

dsn = settings.db.dsn

async def create_user(username: str, access_level: int):
    password = getpass.getpass(f"Enter password for new user '{username}': ")
    confirm_password = getpass.getpass("Confirm password: ")

    if password != confirm_password:
        print("Error: Passwords do not match.", file=sys.stderr)
        sys.exit(1)

    if not password.strip():
        print("Error: Password cannot be empty.", file=sys.stderr)
        sys.exit(1)

    print(f"Hashing password and creating user '{username}' with access level {access_level}...")
    hashed_pw = hash_password(password)

    # Открываем разовое соединение
    async with await AsyncConnection.connect(dsn) as conn:
        try:
            await conn.execute(
                """
                INSERT INTO users (username, password, access_level, active)
                VALUES (%s, %s, %s, TRUE)
                """,
                (username, hashed_pw, access_level)
            )
            await conn.commit()
            print(f"Success! User '{username}' created.")
        except Exception as e:
            await conn.rollback()
            if "unique constraint" in str(e).lower():
                print(f"Error: User '{username}' already exists.", file=sys.stderr)
            else:
                print(f"Database error: {e}", file=sys.stderr)
            sys.exit(1)

async def list_users():
    async with await AsyncConnection.connect(dsn) as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT id, username, access_level, active FROM users ORDER BY id;")
            rows = await cur.fetchall()
            
            if not rows:
                print("No users found in the database.")
                return

            print(f"{'ID':<5} | {'Username':<20} | {'Access Level':<12} | {'Active'}")
            print("-" * 55)
            for row in rows:
                print(f"{row[0]:<5} | {row[1]:<20} | {row[2]:<12} | {row[3]}")

async def toggle_user(username: str, active: bool):
    async with await AsyncConnection.connect(dsn) as conn:
        await conn.execute(
            "UPDATE users SET active = %s WHERE username = %s",
            (active, username)
        )
        await conn.commit()
        status = "activated" if active else "deactivated"
        print(f"User '{username}' has been {status}.")

def main():
    parser = argparse.ArgumentParser(description="MediaSearch CLI for user management")
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_parser = subparsers.add_parser("create-user", help="Create a new user")
    create_parser.add_argument("username", help="Username for the new account")
    create_parser.add_argument("--level", type=int, choices=[0, 1, 2, 3], default=0,
                               help="Access level (0-3). Default is 0. 3 is max admin.")

    subparsers.add_parser("list-users", help="List all users")

    deactivate_parser = subparsers.add_parser("deactivate-user", help="Deactivate a user account")
    deactivate_parser.add_argument("username", help="Username to deactivate")

    activate_parser = subparsers.add_parser("activate-user", help="Activate a user account")
    activate_parser.add_argument("username", help="Username to activate")

    args = parser.parse_args()

    if args.command == "create-user":
        asyncio.run(create_user(args.username, args.level))
    elif args.command == "list-users":
        asyncio.run(list_users())
    elif args.command == "deactivate-user":
        asyncio.run(toggle_user(args.username, False))
    elif args.command == "activate-user":
        asyncio.run(toggle_user(args.username, True))

if __name__ == "__main__":
    main()
