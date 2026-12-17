# GitHub

**Suggested repository name** `hospital-system`

**About** A Flask and MySQL hospital management system with role-based staff access, conflict-checked appointment booking and patient discharge history. Flask runs locally and Docker hosts MySQL.

**Topics** `flask` `mysql` `docker` `python` `hospital-management-system` `database-design`

# LinkedIn draft

What should happen to a patient's appointments when they leave the hospital?

In my first Hospital Management System, clicking Discharge deleted the patient's row. When I revisited the project, I realized I wanted to be able to answer two questions afterward. When did this patient leave, and what happened to their bookings?

I redesigned the project as Hospital System. Discharge now records the date and cancels open appointments in one database transaction. Past visits stay in the register. I also moved the app from SQLite to MySQL, added separate admin and doctor logins, and used a database constraint to prevent two patients from booking the same doctor at the same time.

Like my Mark Management System, this was a way for me to learn database and system design by building something small enough to understand end to end. The part I learned the most from was deciding which rules belong in the database and which depend on the person signed in.

Built with Python, Flask, MySQL and Docker.

GitHub: https://github.com/akshaylearns/hospital-system

#DatabaseDesign #Python #MySQL
