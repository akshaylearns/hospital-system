"""Create local-only credentials for a new installation."""
import secrets
from pathlib import Path

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    settings = (root / ".env.example").read_text()
    for key in ("MYSQL_PASSWORD", "MYSQL_ROOT_PASSWORD", "SECRET_KEY", "ADMIN_PASSWORD"):
        settings = settings.replace(key + "=\n", key + "=" + secrets.token_urlsafe(32) + "\n")
    with (root / ".env").open("x") as file:
        file.write(settings)
    print("Created .env. Your first login uses ADMIN_USERNAME and ADMIN_PASSWORD from that file.")
