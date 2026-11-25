# Wardbook

Wardbook is a hospital management system built with Flask and MySQL. An administrator manages doctor accounts, patients and bookings. Each doctor gets a personal register and schedule. I built it as a follow-up to my Mark Management System to practice relational modeling, authorization and transaction design.

![Wardbook staff sign-in](docs/sign-in.png)

## Run locally

Install Docker Desktop with the Linux container engine (or Docker Engine with Compose). From the repository root, run the following commands. The first command needs Python 3 and runs once per installation.

```sh
python configure.py
docker compose up --build -d
```

Open [Wardbook](http://localhost:8000). Select **Administrator** and sign in with the generated `ADMIN_USERNAME` and `ADMIN_PASSWORD` in your local `.env`. Alternatively, copy `.env.example` to `.env` and fill in unique random secrets manually. Use 12 to 128 characters for the administrator password. The bootstrap settings create the first account on an empty database.

## Try the workflow

1. In **Doctors**, add a fictional doctor, specialty, username and password.
2. In **Patients**, register a fictional patient and assign that doctor.
3. In **Appointments**, book a future 30-minute slot. Book another patient with the same doctor at the same time to see the conflict check.
4. Sign out and select **Doctor**. Use the account you just created to view the assigned patient and schedule. Doctors can cancel bookings and complete visits once their start time arrives.
5. Discharge the patient. Their register entry keeps the admission and discharge dates, and their open bookings become cancelled.

Administrators can permanently delete patients and their appointments. A doctor account can be deleted once it has no linked records. Doctors can discharge their own patients. They cannot create accounts, register patients, delete records or access another doctor's caseload.

## Database design

```mermaid
erDiagram
    USERS ||--o{ PATIENTS : "assigned doctor"
    USERS ||--o{ APPOINTMENTS : "scheduled doctor"
    PATIENTS ||--o{ APPOINTMENTS : has
```

The database has three tables. A single users table gives every staff account a unique username. A patient belongs to one doctor. Booking looks up that assignment on the server. MySQL enforces unique booked slots for each doctor and patient, including concurrent requests. Cancelled and completed appointments retain their original times. Discharge updates the patient and cancels open bookings in one transaction.

The Flask app runs under Gunicorn in one container. MySQL 8.4 runs in a second container on the internal Compose network. A named volume persists records across restarts. The dashboard uses the hospital's local time, configured by `HOSPITAL_TIMEZONE` (default `Asia/Kolkata`). Passwords are hashed and forms use session-bound CSRF tokens.

## Local operation

- Check service status with `docker compose ps`. Inspect startup errors with `docker compose logs web` or `docker compose logs db`.
- Stop with `docker compose down`. Start again with `docker compose up -d`. Keep the volume to retain records.
- Use synthetic records for portfolio demonstrations. The MySQL installation starts fresh. The original prototype's SQLite database and local credentials are excluded from Git and Docker builds.

The schema is in [webapp/schema.sql](webapp/schema.sql). The repository description, topics and LinkedIn draft are in [PORTFOLIO.md](PORTFOLIO.md).


## Test the main workflow

With the stack running, execute the integration test from PowerShell.

```powershell
Get-Content -Raw tests/workflow.py | docker compose exec -T web python -
```

On macOS or Linux, run `docker compose exec -T web python - < tests/workflow.py`. The test uses short-lived fictional accounts and the real MySQL service.
