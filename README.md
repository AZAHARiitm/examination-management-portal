# Examination Management Portal

A Flask-based examination management application.

## Technologies

- Python
- Flask
- Flask-SQLAlchemy
- Flask-Login
- SQLite
- HTML
- CSS
- Bootstrap
- Jinja2

## Installation

Install the required packages:

pip install -r requirements.txt

## Run the application

python app.py

Open this URL in your browser:

http://127.0.0.1:5000

## Default Admin

Email: admin@emp.com

Password: Admin@123

## Roles

Admin:
- Manage courses
- Create examinations
- Manage rubrics
- Approve examiners
- Manage slots and bookings

Examiner:
- Create slots
- View booked students
- Evaluate students

Student:
- Search examinations
- Book slots
- Cancel bookings
- View results

The database is created automatically
when the application starts.