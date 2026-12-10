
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


student = Blueprint(
    "student",
    __name__,
    url_prefix="/student"
)


# --------------------------------------------------
# STUDENT ACCESS CONTROL
# --------------------------------------------------

@student.before_request
@login_required
def check_student():

    if current_user.role != "student":
        abort(403)

    if current_user.status != "active":
        abort(403)


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@student.route("/")
def dashboard():

    bookings = Booking.query.filter_by(
        student_id=current_user.id
    ).order_by(
        Booking.booking_date.desc()
    ).all()

    return render_template(
        "student/dashboard.html",
        bookings=bookings
    )


# --------------------------------------------------
# AVAILABLE EXAMINATIONS
# --------------------------------------------------

@student.route("/examinations")
def examinations():

    search = request.args.get("q", "").strip()

    exams = Examination.query.filter_by(
        status="Booking Open"
    ).all()

    # Only show examinations within the booking period
    now = datetime.now()

    exams = [
        exam for exam in exams
        if exam.booking_start is not None
        and exam.booking_end is not None
        and exam.booking_start <= now <= exam.booking_end
    ]

    if search:

        exams = [
            exam for exam in exams
            if search.lower() in exam.title.lower()
            or search.lower() in exam.course.name.lower()
            or search.lower() in exam.course.code.lower()
        ]

    return render_template(
        "student/examinations.html",
        exams=exams
    )


# --------------------------------------------------
# VIEW AVAILABLE SLOTS
# --------------------------------------------------

@student.route("/slots/<int:exam_id>")
def slots(exam_id):

    exam = db.session.get(Examination, exam_id)

    if exam is None:

        flash("Examination not found.")
        return redirect(url_for("student.examinations"))

    now = datetime.now()

    if exam.status != "Booking Open":

        flash("Booking is not currently open.")
        return redirect(url_for("student.examinations"))

    if (
        exam.booking_start is None
        or exam.booking_end is None
        or now < exam.booking_start
        or now > exam.booking_end
    ):

        flash("Booking is outside the permitted dates.")
        return redirect(url_for("student.examinations"))

    all_slots = Slot.query.filter_by(
        examination_id=exam.id
    ).order_by(
        Slot.date,
        Slot.start_time
    ).all()

    # Show only future slots with available seats
    available_slots = [
        slot for slot in all_slots
        if slot.status != "Cancelled"
        and slot.available_seats > 0
        and (
            slot.date > now.date()
            or (
                slot.date == now.date()
                and slot.start_time > now.time()
            )
        )
    ]

    return render_template(
        "student/slots.html",
        exam=exam,
        slots=available_slots
    )


# --------------------------------------------------
# BOOK AN EXAMINATION SLOT
# --------------------------------------------------

@student.route("/book/<int:slot_id>", methods=["POST"])
def book(slot_id):

    slot = db.session.get(Slot, slot_id)

    if slot is None:

        flash("Slot not found.")
        return redirect(url_for("student.examinations"))

    # Correct relationship name: examination, not exam
    exam = slot.examination

    now = datetime.now()

    if exam.status != "Booking Open":

        flash("Booking is closed.")

    elif (
        exam.booking_start is None
        or exam.booking_end is None
        or now < exam.booking_start
        or now > exam.booking_end
    ):

        flash("Booking is outside the permitted dates.")

    elif slot.status == "Cancelled":

        flash("This slot has been cancelled.")

    elif (
        slot.date < now.date()
        or (
            slot.date == now.date()
            and slot.start_time <= now.time()
        )
    ):

        flash("This examination slot has already passed.")

    else:

        existing = Booking.query.join(Slot).filter(
            Booking.student_id == current_user.id,
            Booking.status == "Booked",
            Slot.examination_id == exam.id
        ).first()

        if existing:

            flash("You have already booked this examination.")

        elif slot.available_seats <= 0:

            slot.status = "Full"
            db.session.commit()

            flash("This slot is full.")

        else:

            booking = Booking(
                student_id=current_user.id,
                slot_id=slot.id,
                status="Booked"
            )

            db.session.add(booking)

            # Update slot status when capacity is reached
            db.session.flush()

            if slot.available_seats <= 0:
                slot.status = "Full"

            db.session.commit()

            flash("Examination slot booked successfully.")

    return redirect(
        url_for(
            "student.slots",
            exam_id=exam.id
        )
    )


# --------------------------------------------------
# MY BOOKINGS
# --------------------------------------------------

@student.route("/bookings")
def bookings():

    my_bookings = Booking.query.filter_by(
        student_id=current_user.id
    ).order_by(
        Booking.booking_date.desc()
    ).all()

    return render_template(
        "student/booking.html",
        bookings=my_bookings
    )


# --------------------------------------------------
# CANCEL BOOKING
# --------------------------------------------------

@student.route("/cancel/<int:booking_id>", methods=["POST"])
def cancel(booking_id):

    booking = db.session.get(Booking, booking_id)

    if booking is None:

        flash("Booking not found.")
        return redirect(url_for("student.bookings"))

    if booking.student_id != current_user.id:
        abort(403)

    exam = booking.slot.examination

    if booking.status != "Booked":

        flash("This booking is already cancelled.")

    elif (
        exam.booking_end is None
        or datetime.now() > exam.booking_end
    ):

        flash("Cancellation deadline has passed.")

    else:

        booking.status = "Cancelled"

        db.session.flush()

        remaining = Booking.query.filter_by(
            slot_id=booking.slot_id,
            status="Booked"
        ).count()

        if remaining < booking.slot.capacity:
            booking.slot.status = "Available"

        db.session.commit()

        flash("Booking cancelled successfully.")

    return redirect(url_for("student.bookings"))


# --------------------------------------------------
# PUBLISHED RESULTS
# --------------------------------------------------

@student.route("/results")
def results():

    evaluations = Evaluation.query.join(Booking).filter(
        Booking.student_id == current_user.id,
        Evaluation.published.is_(True)
    ).all()

    return render_template(
        "student/results.html",
        evaluations=evaluations
    )
