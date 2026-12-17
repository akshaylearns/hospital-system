import os
from pathlib import Path

from getpass import getpass

from app import database


def migrate_passwords(db, admin_username, admin_password):
    """Upgrade an older installation without changing account IDs or linked records."""
    db.execute("SHOW COLUMNS FROM users LIKE 'password'")
    if not db.fetchone():
        db.execute("ALTER TABLE users ADD COLUMN password VARCHAR(128)")
    db.execute("SELECT id,username FROM users WHERE password IS NULL")
    for account in db.fetchall():
        value = admin_password if account["username"] == admin_username else getpass(
            f"Set a local demo password for {account['username']}: "
        )
        if not 1 <= len(value) <= 128:
            raise ValueError("Enter a password of 1 to 128 characters and rerun initialization.")
        db.execute("UPDATE users SET password=%s WHERE id=%s", (value, account["id"]))
    db.execute("ALTER TABLE users MODIFY password VARCHAR(128) NOT NULL, DROP COLUMN password_hash")


def initialize():
    username = os.getenv("ADMIN_USERNAME", "admin")
    password = os.environ["ADMIN_PASSWORD"]
    if not username or len(username) > 60 or not 1 <= len(password) <= 128:
        raise ValueError("Check ADMIN_USERNAME and ADMIN_PASSWORD in .env.")
    with database() as db:
        for statement in Path(__file__).with_name("schema.sql").read_text().split(";"):
            if statement.strip():
                db.execute(statement)
        db.execute("SHOW COLUMNS FROM users LIKE 'password_hash'")
        if db.fetchone():
            migrate_passwords(db, username, password)
        db.execute("SELECT id FROM users WHERE role='admin' LIMIT 1")
        if not db.fetchone():
            db.execute("INSERT INTO users (username,password,role,name) VALUES (%s,%s,'admin','Administrator')",
                       (username, password))


if __name__ == "__main__":
    initialize()
