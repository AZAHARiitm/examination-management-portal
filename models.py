
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

    role = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), default="active")

    department = db.Column(db.String(100))
    contact = db.Column(db.String(20))

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password, password)


class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default="active")


class Examination(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    course_id = db.Column(
        db.Integer,
        db.ForeignKey("course.id"),
        nullable=False
    )

    # Examiner assigned by admin
    examiner_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=True
    )

    title = db.Column(db.String(150), nullable=False)
    exam_type = db.Column(db.String(50))
    duration = db.Column(db.Integer)
    maximum_marks = db.Column(db.Integer)

    slot_start = db.Column(db.DateTime)
    slot_end = db.Column(db.DateTime)

    booking_start = db.Column(db.DateTime)
    booking_end = db.Column(db.DateTime)

    status = db.Column(db.String(30), default="Draft")

    course = db.relationship(
        "Course",
        backref="examinations"
    )

    examiner = db.relationship(
        "User",
        foreign_keys=[examiner_id],
        backref="assigned_examinations"
    )


class Rubric(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    examination_id = db.Column(
        db.Integer,
        db.ForeignKey("examination.id"),
        nullable=False
    )

    criterion = db.Column(db.String(150), nullable=False)
    maximum_marks = db.Column(db.Float, nullable=False)
    weightage = db.Column(db.Float)
    description = db.Column(db.Text)

    examination = db.relationship(
        "Examination",
        backref="rubrics"
    )


class Slot(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    examination_id = db.Column(
        db.Integer,
        db.ForeignKey("examination.id"),
        nullable=False
    )

    examiner_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)

    status = db.Column(db.String(20), default="Available")

    examination = db.relationship(
        "Examination",
        backref="slots"
    )

    examiner = db.relationship(
        "User",
        foreign_keys=[examiner_id]
    )

    @property
    def booked_count(self):
        return Booking.query.filter_by(
            slot_id=self.id,
            status="Booked"
        ).count()

    @property
    def available_seats(self):
        return self.capacity - self.booked_count


class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    student_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    slot_id = db.Column(
        db.Integer,
        db.ForeignKey("slot.id"),
        nullable=False
    )

    booking_date = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    status = db.Column(db.String(20), default="Booked")

    student = db.relationship("User")

    slot = db.relationship(
        "Slot",
        backref="bookings"
    )


class Evaluation(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    booking_id = db.Column(
        db.Integer,
        db.ForeignKey("booking.id"),
        unique=True,
        nullable=False
    )

    marks = db.Column(db.Float, default=0)
    remarks = db.Column(db.Text)
    published = db.Column(db.Boolean, default=False)

    evaluated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    booking = db.relationship(
        "Booking",
        backref=db.backref("evaluation", uselist=False)
    )
