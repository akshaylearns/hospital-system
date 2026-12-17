# Hospital System

Hospital System is a hospital management system built with Flask and MySQL. An administrator manages doctor accounts, patients and bookings. Each doctor gets a personal register and schedule. I built it as a follow-up to my Mark Management System to practice relational modeling, authorization and transaction design.

![Hospital System staff sign-in](docs/hospital-system-sign-in.png)

## Run locally

Use Python 3.12 and Docker Desktop with Linux containers. Run the following commands in PowerShell from the repository root.

### 1. Set up Python and local credentials

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { python configure.py }
```

The setup script creates a private `.env` file with generated passwords. Keep this file between runs.

### 2. Create the MySQL server once

```powershell
# Pass the database credentials from .env to Docker.
Get-Content .env | Where-Object { $_ -match '^MYSQL_(USER|DATABASE|PASSWORD|ROOT_PASSWORD)=' } | ForEach-Object {
    $name, $value = $_ -split '=', 2
    [Environment]::SetEnvironmentVariable($name, $value, 'Process')
}
docker run --name hospital-mysql -p 127.0.0.1:13306:3306 -v hospital_hospital_data:/var/lib/mysql -e MYSQL_DATABASE -e MYSQL_USER -e MYSQL_PASSWORD -e MYSQL_ROOT_PASSWORD -d mysql:8.4
docker logs -f hospital-mysql
```

Wait for the MySQL server to report **ready for connections** on port **3306**, then press Ctrl+C to leave the log viewer. On a new volume the MySQL image creates the `hospital` database and grants `hospital` access to it. On an existing volume it uses the saved accounts and records. The host port is **13306** so the Mark Management System can use **3306** at the same time.

### 3. Start the website on your computer

```powershell
.\.venv\Scripts\python.exe webapp/init_db.py
.\.venv\Scripts\python.exe -m flask --app webapp/app run --port 8000
```

Open [Hospital System](http://localhost:8000) and select **Administrator**. On a fresh database, initialization creates the tables and the first administrator using `ADMIN_USERNAME` and `ADMIN_PASSWORD` from `.env`. On an existing database, sign in with the saved account credentials. On subsequent sessions, run `docker start hospital-mysql`, wait for MySQL to be ready, and launch Flask with the last command above.

## How sign-in works

The login route in `webapp/app.py` looks up the submitted username, password and selected role in the MySQL `users` table. A match starts a Flask session with the account ID. Admins manage the registers, and doctor requests are limited to their assigned records. The `database()` function in the same file opens a connection for the SQL operation and closes it afterward.

This local learning project stores staff passwords as plain text. Use demo passwords because anyone who can read the users table can read them. When upgrading an older installation, run `init_db.py` before starting Flask. It uses the configured admin password and prompts for a replacement password for each other existing account.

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

Your browser sends requests to Flask on `localhost:8000`. Flask reads the MySQL settings from `.env` and connects to `127.0.0.1:13306` as `hospital`. Docker forwards that connection to MySQL on port `3306` inside the container. The named volume stores the database between runs.

To stop the project, press Ctrl+C in the Flask terminal and run `docker stop hospital-mysql`.

The schema is in [webapp/schema.sql](webapp/schema.sql). The repository description, topics and LinkedIn draft are in [PORTFOLIO.md](PORTFOLIO.md).

## Test the main workflow

With MySQL running and the tables initialized, run the integration test from the repository root. It creates temporary fictional accounts and checks booking, discharge and access permissions.

```powershell
$env:PYTHONPATH = 'webapp'
.\.venv\Scripts\python.exe tests/workflow.py
```
