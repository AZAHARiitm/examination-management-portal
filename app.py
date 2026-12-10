from flask import Flask, render_template
from flask_login import LoginManager
from config import Config
from models import db, User

from routes.auth import auth
from routes.admin import admin
from routes.examiner import examiner
from routes.student import student

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "auth.login"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


app.register_blueprint(auth)
app.register_blueprint(admin)
app.register_blueprint(examiner)
app.register_blueprint(student)


@app.route("/")
def home():
    return render_template("index.html")


def create_admin():
    admin_user = User.query.filter_by(role="admin").first()

    if admin_user is None:
        user = User(
            name="Administrator",
            email="admin@emp.com",
            role="admin",
            status="active"
        )

        user.set_password("Admin@123")

        db.session.add(user)
        db.session.commit()


with app.app_context():
    db.create_all()
    create_admin()


if __name__ == "__main__":
    app.run(debug=True)