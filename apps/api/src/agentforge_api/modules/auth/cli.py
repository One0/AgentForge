"""CLI helper to idempotently bootstrap the initial admin account without argv secrets."""

import argparse
import getpass
import sys

from agentforge_api.core.config import get_settings
from agentforge_api.core.errors import AppError
from agentforge_api.modules.auth.service import AuthService


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AgentForge Auth CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    bootstrap = subparsers.add_parser(
        "bootstrap-admin",
        help="Create the initial admin account (reads password from prompt or env var).",
    )
    bootstrap.add_argument("--username", required=False, default="")
    bootstrap.add_argument("--display-name", required=False, default="AgentForge Owner")
    bootstrap.add_argument(
        "--from-env",
        action="store_true",
        help="Read AGENTFORGE_BOOTSTRAP_ADMIN_USERNAME and AGENTFORGE_BOOTSTRAP_ADMIN_PASSWORD.",
    )

    args = parser.parse_args(argv)
    settings = get_settings()
    service = AuthService(settings)

    if args.command == "bootstrap-admin":
        if args.from_env:
            username = settings.agentforge_bootstrap_admin_username.strip() or args.username.strip()
            secret = settings.agentforge_bootstrap_admin_password.get_secret_value()
        else:
            username = args.username.strip() or input("Admin username: ").strip()
            secret = getpass.getpass("Admin password (min 12 chars): ")
            confirm = getpass.getpass("Confirm admin password: ")
            if secret != confirm:
                print("ERROR: Passwords do not match.", file=sys.stderr)
                return 1

        if not username or not secret:
            print("ERROR: Username and password are required.", file=sys.stderr)
            return 1

        try:
            _created, message = service.bootstrap_admin(
                username=username,
                display_name=args.display_name,
                password=secret,
            )
        except AppError as exc:
            print(f"ERROR ({exc.code}): {exc.message}", file=sys.stderr)
            return 1

        print(message)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
