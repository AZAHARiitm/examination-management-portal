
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

from models import db, Examination, Slot, Booking, Evaluation

from datetime import datetime


examiner = Blueprint(
    "examiner",
    __name__,
    url_prefix="/examiner"
)


# --------------------------------------------------
# EXAMINER ACCESS CONTROL
# --------------------------------------------------

@examiner.before_request
@login_required
def check_examiner():

    if current_user.role != "examiner":
        abort(403)

    if current_user.status != "active":
        abort(403)


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@examiner.route("/")
def dashboard():

    examinations = Examination.query.filter_by(
        examiner_id=current_user.id
    ).all()

    slots = Slot.query.filter_by(
        examiner_id=current_user.id
    ).all()

    bookings = Booking.query.join(Slot).filter(
        Slot.examiner_id == current_user.id,
        Booking.status == "Booked"
    ).all()

    pending = sum(
        1 for booking in bookings
        if booking.evaluation is None
    )

    return render_template(
        "examiner/dashboard.html",
        examinations=examinations,
        slots=slots,
        bookings=bookings,
        pending=pending
    )


# --------------------------------------------------
# MY ASSIGNED EXAMINATIONS
# --------------------------------------------------

@examiner.route("/examinations")
def examinations():

    exams = Examination.query.filter_by(
        examiner_id=current_user.id
    ).all()

    return render_template(
        "examiner/examinations.html",
        examinations=exams
    )


# --------------------------------------------------
# CREATE AND VIEW SLOTS
# --------------------------------------------------

@examiner.route("/slots", methods=["GET", "POST"])
def slots():

    if request.method == "POST":

        try:

            exam_id = int(request.form["exam_id"])

            date = datetime.strptime(
                request.form["date"],
                "%Y-%m-%d"
            ).date()

            start = datetime.strptime(
                request.form["start_time"],
                "%H:%M"
            ).time()

            end = datetime.strptime(
                request.form["end_time"],
                "%H:%M"
            ).time()

            capacity = int(request.form["capacity"])

        except (ValueError, KeyError, TypeError):

            flash("Please enter valid slot details.")
            return redirect(url_for("examiner.slots"))

        exam = db.session.get(Examination, exam_id)

        now = datetime.now()

        if exam is None:

            flash("Examination not found.")

        elif exam.examiner_id != current_user.id:

            abort(403)

        elif exam.status != "Slot Creation":

            flash("Slot creation is currently closed.")

        elif exam.slot_start is None or exam.slot_end is None:

            flash("Slot creation dates are not configured.")

        elif now < exam.slot_start or now > exam.slot_end:

            flash("Slot creation deadline is not active.")

        elif start >= end:

            flash("End time must be after start time.")

        elif capacity < 1:

            flash("Capacity must be at least one.")

        elif date < now.date():

            flash("You cannot create a slot for a past date.")

        else:

            slot = Slot(
                examination_id=exam.id,
                examiner_id=current_user.id,
                date=date,
                start_time=start,
                end_time=end,
                capacity=capacity
            )

            db.session.add(slot)
            db.session.commit()

            flash("Slot created successfully.")

        return redirect(url_for("examiner.slots"))

    exams = Examination.query.filter_by(
        examiner_id=current_user.id,
        status="Slot Creation"
    ).all()

    my_slots = Slot.query.filter_by(
        examiner_id=current_user.id
    ).all()

    return render_template(
        "examiner/slots.html",
        exams=exams,
        slots=my_slots
    )


# --------------------------------------------------
# DELETE SLOT
# --------------------------------------------------

@examiner.route(
    "/slots/delete/<int:slot_id>",
    methods=["POST"]
)
def delete_slot(slot_id):

    slot = db.session.get(Slot, slot_id)

    if slot is None:

        flash("Slot not found.")

    elif slot.examiner_id != current_user.id:

        abort(403)

    elif slot.booked_count == 0:

        db.session.delete(slot)
        db.session.commit()

        flash("Slot deleted successfully.")

    else:

        flash("Cannot delete a slot with bookings.")

    return redirect(url_for("examiner.slots"))


# --------------------------------------------------
# BOOKED STUDENTS
# --------------------------------------------------

@examiner.route("/students")
def students():

    bookings = Booking.query.join(Slot).filter(
        Slot.examiner_id == current_user.id,
        Booking.status == "Booked"
    ).all()

    return render_template(
        "examiner/students.html",
        bookings=bookings
    )


# --------------------------------------------------
# EVALUATE STUDENT
# --------------------------------------------------

@examiner.route(
    "/evaluate/<int:booking_id>",
    methods=["GET", "POST"]
)
def evaluate(booking_id):

    booking = db.session.get(Booking, booking_id)

    if booking is None:

        flash("Booking not found.")
        return redirect(url_for("examiner.students"))

    if booking.slot.examiner_id != current_user.id:

        abort(403)

    if booking.status != "Booked":

        flash("This booking is not active.")
        return redirect(url_for("examiner.students"))

    evaluation = Evaluation.query.filter_by(
        booking_id=booking.id
    ).first()

    if request.method == "POST":

        try:

            marks = float(request.form["marks"])

        except (ValueError, KeyError, TypeError):

            flash("Please enter valid marks.")

            return redirect(
                url_for(
                    "examiner.evaluate",
                    booking_id=booking.id
                )
            )

        remarks = request.form.get(
            "remarks",
            ""
        ).strip()

        maximum = booking.slot.examination.maximum_marks

        if marks < 0 or marks > maximum:

            flash(
                f"Marks must be between 0 and {maximum}."
            )

        else:

            if evaluation is None:

                evaluation = Evaluation(
                    booking_id=booking.id
                )

                db.session.add(evaluation)

            evaluation.marks = marks
            evaluation.remarks = remarks

            evaluation.published = (
                request.form.get("published") == "yes"
            )

            evaluation.evaluated_at = datetime.now()

            db.session.commit()

            flash("Evaluation saved successfully.")

            return redirect(
                url_for("examiner.students")
            )

    return render_template(
        "examiner/evaluation.html",
        booking=booking,
        evaluation=evaluation
    )
