"""Exercise the local Flask app using disposable fictional records."""
import os
import secrets
import unittest
from datetime import datetime, timedelta

from app import app


class HospitalWorkflow(unittest.TestCase):
    def setUp(self):
        self.admin = app.test_client()
        self.doctor = app.test_client()
        self.login(self.admin, "admin", os.environ["ADMIN_USERNAME"], os.environ["ADMIN_PASSWORD"])

    def post(self, client, path, **fields):
        with client.session_transaction() as state:
            fields["csrf"] = state["csrf"]
        return client.post(path, data=fields, follow_redirects=True)

    def login(self, client, role, username, password):
        path = f"/login/{role}"
        client.get(path)
        response = self.post(client, path, username=username, password=password)
        self.assertIn(b"Hospital overview", response.data)

    def test_register(self):
        from app import database
        def lookup(sql, value):
            with database() as db:
                db.execute(sql, (value,))
                return db.fetchone()["id"]

        password = secrets.token_urlsafe(24)
        ids = []
        for _ in range(2):
            name = "fiction-" + secrets.token_hex(6)
            self.post(self.admin, "/actions/add-doctor", username=name, name=name,
                      specialty="Test", password=password)
            doctor = lookup("SELECT id FROM users WHERE username=%s", name)
            self.addCleanup(self.post, self.admin, "/actions/delete-doctor", doctor_id=doctor)
            self.post(self.admin, "/actions/add-patient", name=name, age="35", doctor_id=doctor)
            patient = lookup("SELECT id FROM patients WHERE doctor_id=%s", doctor)
            self.addCleanup(self.post, self.admin, "/actions/delete-patient", patient_id=patient)
            ids.append((name, patient))
        own, other = ids
        self.login(self.doctor, "doctor", own[0], password)
        self.assertNotIn(other[0].encode(), self.doctor.get("/register/patients").data)
        self.assertEqual(self.post(self.doctor, "/actions/discharge", patient_id=other[1]).status_code, 403)
        self.assertEqual(self.doctor.post("/actions/discharge").status_code, 400)
        data = dict(patient_id=own[1], starts_at=(datetime.now()+timedelta(days=3)).strftime("%Y-%m-%dT10:30"))
        self.assertIn(b"Appointment booked.", self.post(self.doctor, "/actions/book", **data).data)
        self.assertIn(b"already booked", self.post(self.admin, "/actions/book", **data).data)
        self.assertIn(b"Patient discharged", self.post(self.doctor, "/actions/discharge", patient_id=own[1]).data)
        self.assertIn(b"Cancelled", self.doctor.get("/register/appointments").data)
        self.assertIn(b"already been discharged", self.post(self.admin, "/actions/book", **data).data)


if __name__ == "__main__":
    unittest.main()
