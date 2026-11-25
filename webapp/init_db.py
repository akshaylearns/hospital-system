import os
from pathlib import Path

from werkzeug.security import generate_password_hash

from db import credentials, database


def initialize():
    username = os.getenv("ADMIN_USERNAME", "admin")
    password = os.environ["ADMIN_PASSWORD"]
    credentials(username, password)
    with database() as db:
        for statement in Path(__file__).with_name("schema.sql").read_text().split(";"):
            if statement.strip():
                db.execute(statement)
        db.execute("SELECT id FROM users WHERE role='admin' LIMIT 1")
        if not db.fetchone():
            db.execute("INSERT INTO users (username,password_hash,role,name) VALUES (%s,%s,'admin','Administrator')",
                       (username, generate_password_hash(password)))


if __name__ == "__main__":
    initialize()
