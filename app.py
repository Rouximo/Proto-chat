from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, render_template, session, request, redirect, url_for
import random
import sqlite3

def init_db():
    conn = sqlite3.connect("users.db")
    c = conn.cursor()

    # Messages table
    c.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sender_id INTEGER NOT NULL,
        receiver_id INTEGER NOT NULL,
        message TEXT NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Friends table
    c.execute("""
    CREATE TABLE IF NOT EXISTS friends (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        friend_id INTEGER NOT NULL
    )
    """)

    conn.commit()
    conn.close()


app = Flask(__name__)
app.secret_key = "something_random_here"

init_db()

users={}

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        hashed_password = generate_password_hash(password)

        try:
            conn = sqlite3.connect("users.db")
            cursor = conn.cursor()

            cursor.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username, hashed_password)
            )

            conn.commit()
            conn.close()

            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            return "Username already exists."

    return render_template("signup.html")


@app.route("/add_friend", methods=["POST"])
def add_friend():
    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]
    friend_id = request.form["friend_id"]

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO friends (user_id, friend_id) VALUES (?, ?)",
        (user_id, friend_id)
    )

    conn.commit()
    conn.close()

    return redirect("/profile")


@app.route("/chat/<int:friend_id>", methods=["GET", "POST"])
def chat(friend_id):
    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    if request.method == "POST":
        message = request.form["message"]

        cursor.execute(
            "INSERT INTO messages (sender_id, receiver_id, message) VALUES (?, ?, ?)",
            (user_id, friend_id, message)
        )
        conn.commit()

    # Get chat history
    cursor.execute("""
        SELECT sender_id, message FROM messages
        WHERE (sender_id = ? AND receiver_id = ?)
        OR (sender_id = ? AND receiver_id = ?)
        ORDER BY timestamp
    """, (user_id, friend_id, friend_id, user_id))

    messages = cursor.fetchall()

    conn.close()

    return render_template("chat.html", messages=messages, friend_id=friend_id)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()

        cursor.execute("SELECT id, password FROM users WHERE username = ?", (username,))
        result = cursor.fetchone()

        conn.close()

        if result and check_password_hash(result[1], password):
            session["user"] = username
            session["user_id"] = result[0]
            return redirect(url_for("home"))
        else:
            return "Invalid username or password."

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("home"))


@app.route("/profile")
def profile():
    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("SELECT friend_id FROM friends WHERE user_id = ?", (user_id,))
    friends = cursor.fetchall()

    conn.close()

    return render_template(
        "profile.html",
        username=session["user"],
        user_id=user_id,
        friends=friends
    )


@app.route("/customize", methods=["GET", "POST"])
def customize():
    if request.method == "POST":
        theme = request.form.get("theme")
        session["theme"] = theme
        return redirect("/")
    return render_template("customize.html")


@app.route("/")
def home():
    if "user" not in session:
        guest_id = random.randint(1000, 9999)
        session["user"] = f"Guest_{guest_id}"

    return render_template("index.html", username=session["user"])

if __name__ == "__main__":
  app.run()
