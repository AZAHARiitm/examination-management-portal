
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort
)

from flask_login import login_required, current_user

from models import (
    db, User, Course, Examination,
    Rubric, Slot, Booking
)

from datetime import datetime


admin = Blueprint("admin", __name__, url_prefix="/admin")


# ---------------- ADMIN ACCESS ----------------

@admin.before_request
@login_required
def check_admin():

    if current_user.role != "admin":
        abort(403)


# ---------------- DASHBOARD ----------------

@admin.route("/")
def dashboard():

    return render_template(
        "admin/dashboard.html",
        courses=Course.query.count(),
        exams=Examination.query.count(),
        examiners=User.query.filter_by(role="examiner").count(),
        students=User.query.filter_by(role="student").count(),
        slots=Slot.query.count(),
        bookings=Booking.query.count()
    )


# ---------------- COURSES ----------------

@admin.route("/courses", methods=["GET", "POST"])
def courses():

    if request.method == "POST":

        code = request.form["code"].upper().strip()
        name = request.form["name"].strip()
        description = request.form.get("description", "")

        existing = Course.query.filter_by(code=code).first()

        if existing:
            flash("Course code already exists.")

        else:
            course = Course(
                code=code,
                name=name,
                description=description
            )

            db.session.add(course)
            db.session.commit()

            flash("Course created successfully.")

        return redirect(url_for("admin.courses"))

    return render_template(
        "admin/courses.html",
        courses=Course.query.all()
    )


@admin.route("/courses/delete/<int:course_id>", methods=["POST"])
def delete_course(course_id):

    course = db.session.get(Course, course_id)

    if course:

        if course.examinations:
            flash("Course has examinations. Cannot delete.")

        else:
            db.session.delete(course)
            db.session.commit()
            flash("Course deleted.")

    return redirect(url_for("admin.courses"))


# ---------------- EXAMINATIONS ----------------

@admin.route("/examinations", methods=["GET", "POST"])
def examinations():

    if request.method == "POST":

        try:
            exam = Examination(
                course_id=int(request.form["course_id"]),
                title=request.form["title"].strip(),
                exam_type=request.form["exam_type"],
                duration=int(request.form["duration"]),
                maximum_marks=int(request.form["maximum_marks"]),
                slot_start=datetime.strptime(
                    request.form["slot_start"], "%Y-%m-%dT%H:%M"
                ),
                slot_end=datetime.strptime(
                    request.form["slot_end"], "%Y-%m-%dT%H:%M"
                ),
                booking_start=datetime.strptime(
                    request.form["booking_start"], "%Y-%m-%dT%H:%M"
                ),
                booking_end=datetime.strptime(
                    request.form["booking_end"], "%Y-%m-%dT%H:%M"
                ),
                status="Draft"
            )

            db.session.add(exam)
            db.session.commit()

            flash("Examination created.")

        except (ValueError, KeyError):
            db.session.rollback()
            flash("Please enter valid examination details.")

        return redirect(url_for("admin.examinations"))

    return render_template(
        "admin/examinations.html",
        exams=Examination.query.all(),
        courses=Course.query.all(),
        examiners=User.query.filter_by(
            role="examiner",
            status="active"
        ).all()
    )


# ---------------- ASSIGN EXAMINER ----------------

@admin.route(
    "/examinations/assign/<int:exam_id>",
    methods=["POST"]
)
def assign_examiner(exam_id):

    exam = db.session.get(Examination, exam_id)

    examiner_id = request.form.get("examiner_id", type=int)

    examiner = db.session.get(User, examiner_id) if examiner_id else None

    if exam is None:
        flash("Examination not found.")

    elif examiner is None or examiner.role != "examiner":
        flash("Please select a valid examiner.")

    elif examiner.status != "active":
        flash("Only active examiners can be assigned.")

    else:
        exam.examiner_id = examiner.id
        db.session.commit()

        flash("Examiner assigned successfully.")

    return redirect(url_for("admin.examinations"))


# ---------------- EXAMINATION STATUS ----------------

@admin.route("/examinations/status/<int:exam_id>", methods=["POST"])
def update_exam_status(exam_id):

    exam = db.session.get(Examination, exam_id)

    status = request.form.get("status")

    allowed_status = [
        "Draft",
        "Slot Creation",
        "Booking Open",
        "Closed",
        "Completed"
    ]

    if exam and status in allowed_status:

        exam.status = status
        db.session.commit()

        flash("Examination status updated.")

    return redirect(url_for("admin.examinations"))


# ---------------- DELETE EXAMINATION ----------------

@admin.route("/examinations/delete/<int:exam_id>", methods=["POST"])
def delete_exam(exam_id):

    exam = db.session.get(Examination, exam_id)

    if exam:

        if exam.slots:
            flash("Remove slots first before deleting examination.")

        else:
            for rubric in exam.rubrics:
                db.session.delete(rubric)

            db.session.delete(exam)
            db.session.commit()

            flash("Examination deleted.")

    return redirect(url_for("admin.examinations"))


# ---------------- RUBRICS ----------------

@admin.route("/rubrics", methods=["GET", "POST"])
def rubrics():

    if request.method == "POST":

        rubric = Rubric(
            examination_id=int(request.form["exam_id"]),
            criterion=request.form["criterion"],
            maximum_marks=float(request.form["maximum_marks"]),
            weightage=float(request.form["weightage"]),
            description=request.form["description"]
        )

        db.session.add(rubric)
        db.session.commit()

        flash("Rubric added.")

        return redirect(url_for("admin.rubrics"))

    return render_template(
        "admin/rubrics.html",
        exams=Examination.query.all(),
        rubrics=Rubric.query.all()
    )


@admin.route("/rubrics/delete/<int:rubric_id>", methods=["POST"])
def delete_rubric(rubric_id):

    rubric = db.session.get(Rubric, rubric_id)

    if rubric:
        db.session.delete(rubric)
        db.session.commit()

    return redirect(url_for("admin.rubrics"))


# ---------------- EXAMINERS ----------------

@admin.route("/examiners")
def examiners():

    users = User.query.filter_by(role="examiner").all()

    return render_template(
        "admin/examiners.html",
        examiners=users
    )


@admin.route("/examiners/<int:user_id>/<action>", methods=["POST"])
def examiner_action(user_id, action):

    examiner = db.session.get(User, user_id)

    if examiner and examiner.role == "examiner":

        if action == "approve":
            examiner.status = "active"

        elif action == "deactivate":
            examiner.status = "inactive"

        elif action == "activate":
            examiner.status = "active"

        else:
            flash("Invalid action.")
            return redirect(url_for("admin.examiners"))

        db.session.commit()
        flash("Examiner status changed.")

    return redirect(url_for("admin.examiners"))


# ---------------- SLOTS ----------------

@admin.route("/slots")
def slots():

    all_slots = Slot.query.order_by(
        Slot.date,
        Slot.start_time
    ).all()

    examiners = User.query.filter_by(
        role="examiner",
        status="active"
    ).all()

    return render_template(
        "admin/slots.html",
        slots=all_slots,
        examiners=examiners
    )


@admin.route("/slots/reassign/<int:slot_id>", methods=["POST"])
def reassign_examiner(slot_id):

    slot = db.session.get(Slot, slot_id)

    examiner_id = request.form.get("examiner_id", type=int)

    examiner = db.session.get(User, examiner_id) if examiner_id else None

    if slot and examiner and examiner.role == "examiner" and examiner.status == "active":

        slot.examiner_id = examiner.id

        db.session.commit()

        flash("Examiner reassigned.")

    else:
        flash("Invalid slot or examiner.")

    return redirect(url_for("admin.slots"))


# ---------------- BOOKINGS ----------------

@admin.route("/bookings", methods=["GET", "POST"])
def bookings():

    if request.method == "POST":

        booking_id = request.form.get("booking_id", type=int)
        new_slot_id = request.form.get("slot_id", type=int)

        booking = db.session.get(Booking, booking_id) if booking_id else None
        new_slot = db.session.get(Slot, new_slot_id) if new_slot_id else None

        if booking and new_slot:

            if new_slot.available_seats > 0:

                if new_slot.examination_id == booking.slot.examination_id:

                    booking.slot_id = new_slot.id
                    db.session.commit()

                    flash("Booking rescheduled.")

                else:
                    flash("Choose a slot from the same examination.")

            else:
                flash("Target slot is full.")

        else:
            flash("Invalid booking or slot.")

        return redirect(url_for("admin.bookings"))

    query = request.args.get("q", "")

    all_bookings = Booking.query.join(User).all()

    if query:
        all_bookings = [
            b for b in all_bookings
            if query.lower() in b.student.name.lower()
        ]

    return render_template(
        "admin/bookings.html",
        bookings=all_bookings
    )
