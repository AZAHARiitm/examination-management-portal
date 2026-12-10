from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user
from models import db, User

auth = Blueprint("auth", __name__)


@auth.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"].lower().strip()
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):

            if user.status != "active":
                flash("Your account is not approved yet.")
                return redirect(url_for("auth.login"))

            login_user(user)

            if user.role == "admin":
                return redirect(url_for("admin.dashboard"))

            elif user.role == "examiner":
                return redirect(url_for("examiner.dashboard"))

            else:
                return redirect(url_for("student.dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


@auth.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"].lower().strip()
        password = request.form["password"]
        role = request.form["role"]

        if role not in ["student", "examiner"]:
            flash("Invalid role.")
            return redirect(url_for("auth.register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("auth.register"))

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("Email already registered.")
            return redirect(url_for("auth.register"))

        status = "active"

        if role == "examiner":
            status = "pending"

        user = User(
            name=name,
            email=email,
            role=role,
            status=status,
            department=request.form.get("department"),
            contact=request.form.get("contact")
        )

        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        flash("Registration successful.")

        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth.route("/logout")
def logout():

    logout_user()

    return redirect(url_for("home"))