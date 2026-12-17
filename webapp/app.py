import hmac
import os
import secrets
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from mysql.connector import IntegrityError
from contextlib import contextmanager

from pathlib import Path

import mysql.connector
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


@contextmanager
def database():
    """Open a MySQL cursor and commit the operation if it succeeds."""
    connection = mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.environ["MYSQL_USER"],
        password=os.environ["MYSQL_PASSWORD"],
        database=os.environ["MYSQL_DATABASE"],
    )
    try:
        with connection.cursor(dictionary=True, buffered=True) as cursor:
            yield cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

app = Flask(__name__)
app.config.update(SECRET_KEY=os.environ["SECRET_KEY"], SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_HTTPONLY=True, PERMANENT_SESSION_LIFETIME=timedelta(hours=8))
zone = ZoneInfo(os.getenv("HOSPITAL_TIMEZONE", "Asia/Kolkata"))


def now():
    return datetime.now(zone).replace(tzinfo=None)


@app.before_request
def authorize():
    if request.endpoint in (None, "static"):
        return
    session.setdefault("csrf", secrets.token_hex(32))
    if request.method == "POST" and not hmac.compare_digest(
            session["csrf"].encode(), request.form.get("csrf", "").encode()):
        abort(400)
    g.user = None
    if session.get("uid"):
        with database() as db:
            db.execute("SELECT id,name,role FROM users WHERE id=%s", (session["uid"],))
            g.user = db.fetchone()
    if not g.user and request.endpoint != "login":
        return redirect(url_for("login", role="admin"))


@app.route("/login/<role>", methods=["GET", "POST"])
def login(role):
    if role not in ("admin", "doctor"):
        abort(404)
    if g.user:
        return redirect(url_for("workspace"))
    if request.method == "POST":
        with database() as db:
            db.execute("SELECT id FROM users WHERE username=%s AND BINARY password=%s AND role=%s",
                       (request.form.get("username", "").strip(), request.form.get("password", ""), role))
            user = db.fetchone()
        if user:
            session.clear()
            session.permanent = True
            session["uid"] = user["id"]
            return redirect(url_for("workspace"))
        flash("Check your username, password and selected role.", "error")
    return render_template("login.html", role=role)


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login", role="admin"))


@app.get("/")
@app.get("/register/<page>")
def workspace(page="overview"):
    if page not in ("overview", "patients", "doctors", "appointments"):
        abort(404)
    admin = g.user["role"] == "admin"
    if page == "doctors" and not admin:
        abort(403)
    scope = () if admin else (g.user["id"],)
    with database() as db:
        db.execute("SELECT id,name,specialty,username FROM users WHERE role='doctor'" +
                   ("" if admin else " AND id=%s") + " ORDER BY name,id", scope)
        doctors = db.fetchall()
        db.execute("SELECT p.*,u.name AS doctor FROM patients p JOIN users u ON u.id=p.doctor_id" +
                   ("" if admin else " WHERE p.doctor_id=%s") + " ORDER BY p.id DESC", scope)
        patients = db.fetchall()
        db.execute("SELECT a.*,p.name AS patient,u.name AS doctor FROM appointments a "
                   "JOIN patients p ON p.id=a.patient_id JOIN users u ON u.id=a.doctor_id" +
                   ("" if admin else " WHERE a.doctor_id=%s") + " ORDER BY starts_at,a.id", scope)
        visits = db.fetchall()
    current = now()
    today = [v for v in visits if v["starts_at"].date() == current.date() and v["status"] != "Cancelled"]
    return render_template("workspace.html", page=page, admin=admin, patients=patients, doctors=doctors,
                           visits=visits, today=today, current=current, zone=zone.key,
                           active=[p for p in patients if not p["discharged_at"]])


def field(name):
    value = request.form.get(name, "").strip()
    if not 1 <= len(value) <= 100:
        raise ValueError("Enter a value of 1 to 100 characters.")
    return value


def number(name):
    try:
        return int(request.form.get(name, ""))
    except ValueError:
        raise ValueError("Choose a valid record or enter a whole number.") from None


def patient_record(db):
    db.execute("SELECT * FROM patients WHERE id=%s FOR UPDATE", (number("patient_id"),))
    patient = db.fetchone()
    if not patient:
        abort(404)
    if g.user["role"] == "doctor" and patient["doctor_id"] != g.user["id"]:
        abort(403)
    return patient


@app.post("/actions/<action>")
def change(action):
    pages = {"add-doctor": "doctors", "delete-doctor": "doctors", "add-patient": "patients",
             "discharge": "patients", "delete-patient": "patients", "book": "appointments",
             "complete": "appointments", "cancel": "appointments"}
    if action not in pages:
        abort(404)
    if action in ("add-doctor", "delete-doctor", "add-patient", "delete-patient") and g.user["role"] != "admin":
        abort(403)
    try:
        with database() as db:
            if action == "add-doctor":
                username, password = field("username"), request.form.get("password", "")
                if len(username) > 60 or not 1 <= len(password) <= 128:
                    raise ValueError("Enter a username up to 60 characters and a password up to 128 characters.")
                db.execute("INSERT INTO users (role,name,specialty,username,password) "
                           "VALUES ('doctor',%s,%s,%s,%s)",
                           (field("name"), field("specialty"), username, password))
            elif action == "delete-doctor":
                db.execute("DELETE FROM users WHERE id=%s AND role='doctor'", (number("doctor_id"),))
                if not db.rowcount:
                    abort(404)
            elif action == "add-patient":
                doctor_id, age = number("doctor_id"), number("age")
                if not 0 <= age <= 125:
                    raise ValueError("Enter an age between 0 and 125.")
                db.execute("SELECT id FROM users WHERE role='doctor' AND id=%s FOR UPDATE", (doctor_id,))
                if not db.fetchone():
                    raise ValueError("Select an existing doctor.")
                db.execute("INSERT INTO patients (name,age,doctor_id,admitted_at) VALUES (%s,%s,%s,%s)",
                           (field("name"), age, doctor_id, now()))
            elif action in ("book", "discharge", "delete-patient"):
                patient = patient_record(db)
                pid = patient["id"]
                if action == "delete-patient":
                    db.execute("DELETE FROM patients WHERE id=%s", (pid,))
                elif patient["discharged_at"]:
                    raise ValueError("This patient has already been discharged.")
                elif action == "discharge":
                    db.execute("UPDATE patients SET discharged_at=%s WHERE id=%s", (now(), pid))
                    db.execute("UPDATE appointments SET status='Cancelled' WHERE patient_id=%s AND status='Booked'", (pid,))
                else:
                    try:
                        start = datetime.fromisoformat(field("starts_at"))
                    except ValueError:
                        raise ValueError("Choose a valid appointment date and time.") from None
                    if start.tzinfo or start <= now() or start.minute % 30 or start.second or start.microsecond:
                        raise ValueError("Choose a future appointment on the hour or half hour.")
                    db.execute("INSERT INTO appointments (patient_id,doctor_id,starts_at) VALUES (%s,%s,%s)",
                               (pid, patient["doctor_id"], start))
            else:
                db.execute("SELECT * FROM appointments WHERE id=%s FOR UPDATE", (number("appointment_id"),))
                visit = db.fetchone()
                if not visit:
                    abort(404)
                if g.user["role"] == "doctor" and visit["doctor_id"] != g.user["id"]:
                    abort(403)
                if visit["status"] != "Booked":
                    raise ValueError("This appointment is already closed.")
                if action == "complete" and visit["starts_at"] > now():
                    raise ValueError("This appointment has not started yet.")
                status = "Completed" if action == "complete" else "Cancelled"
                db.execute("UPDATE appointments SET status=%s WHERE id=%s", (status, visit["id"]))
        flash({"book": "Appointment booked.", "discharge": "Patient discharged. Open bookings cancelled.",
               "complete": "Appointment completed.", "cancel": "Appointment cancelled."}.get(action, "Register updated."))
    except ValueError as exc:
        flash(str(exc), "error")
    except IntegrityError:
        flash({"book": "That appointment slot is already booked.", "add-doctor": "That username is in use.",
               "delete-doctor": "This doctor has linked patient records."}.get(action, "The record could not be saved."), "error")
    return redirect(url_for("workspace", page=pages[action]))
