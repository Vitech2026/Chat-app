from flask import Flask, render_template, request, redirect, session
from flask_socketio import SocketIO, emit
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import requests

app = Flask(__name__)

app.config["SECRET_KEY"] = "secret"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"

db = SQLAlchemy(app)

socketio = SocketIO(app, async_mode="threading")

rooms = ["general", "games", "study"]


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True)
    password = db.Column(db.String(200))


@app.route("/")
def index():

    if "user" in session:
        return redirect("/rooms")

    return redirect("/login")


@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form["username"]
        password = generate_password_hash(
            request.form["password"]
        )

        user = User(
            username=username,
            password=password
        )

        db.session.add(user)
        db.session.commit()

        return redirect("/login")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        user = User.query.filter_by(
            username=username
        ).first()

        if user and check_password_hash(
                user.password,
                password
        ):
            session["user"] = username
            return redirect("/rooms")

    return render_template("login.html")


@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")


@app.route("/rooms", methods=["GET", "POST"])
def room_list():

    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":

        room = request.form["room"]

        if room and room not in rooms:
            rooms.append(room)

    return render_template(
        "rooms.html",
        rooms=rooms
    )


@app.route("/join/<room>")
def join(room):

    if "user" not in session:
        return redirect("/login")

    session["room"] = room

    return redirect("/chat")


@app.route("/chat")
def chat():

    if "user" not in session:
        return redirect("/login")

    room = session.get(
        "room",
        "general"
    )

    return render_template(
        "chat.html",
        username=session["user"],
        room=room
    )


@socketio.on("message")
def handle_message(data):

    username = session.get(
        "user",
        "Anon"
    )

    room = session.get(
        "room",
        "general"
    )


    if data.startswith("/ai"):

        prompt = data.replace(
            "/ai",
            ""
        ).strip()

        try:

            response = requests.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": "llama3.2:1b",
                    "prompt": prompt,
                    "stream": False
                }
            )

            ai_text = response.json()[
                "response"
            ]

            emit(
                "message",
                f"AI: {ai_text}",
                broadcast=True
            )

        except:

            emit(
                "message",
                "AI недоступен",
                broadcast=True
            )

    else:

        emit(
            "message",
            f"[{room}] {username}: {data}",
            broadcast=True
        )


if __name__ == "__main__":

    with app.app_context():
        db.create_all()

    print("База создана")
    print("Запускаю сервер...")

    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        allow_unsafe_werkzeug=True
    )
