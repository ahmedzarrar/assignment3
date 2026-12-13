import os
import time
from functools import wraps

import psycopg2
from psycopg2.errors import UniqueViolation
from psycopg2.extras import RealDictCursor
from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-me")

DB = {
    "host": os.environ.get("DB_HOST", "db"),
    "port": int(os.environ.get("DB_PORT", "5432")),
    "dbname": os.environ.get("DB_NAME", "studyplanner"),
    "user": os.environ.get("DB_USER", "sp"),
    "password": os.environ.get("DB_PASSWORD", "sp_pass"),
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    course VARCHAR(100) DEFAULT '',
    priority VARCHAR(10) NOT NULL DEFAULT 'medium',
    done BOOLEAN NOT NULL DEFAULT FALSE
);
"""


def run(sql, params=(), fetch=None):
    conn = psycopg2.connect(**DB)
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            result = None
            if fetch == "one":
                result = cur.fetchone()
            elif fetch == "all":
                result = cur.fetchall()
        conn.commit()
        return result
    finally:
        conn.close()


def init_db():
    for _ in range(30):
        try:
            run(SCHEMA)
            return
        except psycopg2.OperationalError:
            time.sleep(2)
    raise RuntimeError("Database not reachable")


init_db()


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


@app.route("/health")
def health():
    run("SELECT 1")
    return "ok"


@app.route("/")
def index():
    return redirect(url_for("tasks" if "user_id" in session else "login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Username and password are required.", "error")
            return render_template("register.html")
        try:
            run(
                "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                (username, generate_password_hash(password)),
            )
        except UniqueViolation:
            flash("Username already taken.", "error")
            return render_template("register.html")
        flash("Account created. Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = run("SELECT * FROM users WHERE username = %s", (username,), fetch="one")
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("tasks"))
        flash("Invalid username or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/tasks")
@login_required
def tasks():
    rows = run(
        "SELECT * FROM tasks WHERE user_id = %s ORDER BY id DESC",
        (session["user_id"],),
        fetch="all",
    )
    open_count = sum(1 for r in rows if not r["done"])
    return render_template(
        "tasks.html", tasks=rows, open_count=open_count, username=session["username"]
    )


@app.route("/tasks/add", methods=["POST"])
@login_required
def add_task():
    title = request.form.get("title", "").strip()
    course = request.form.get("course", "").strip()
    priority = request.form.get("priority", "medium")
    if priority not in ("low", "medium", "high"):
        priority = "medium"
    if not title:
        flash("Task title is required.", "error")
    else:
        run(
            "INSERT INTO tasks (user_id, title, course, priority) VALUES (%s, %s, %s, %s)",
            (session["user_id"], title, course, priority),
        )
    return redirect(url_for("tasks"))


@app.route("/tasks/<int:task_id>/done", methods=["POST"])
@login_required
def mark_done(task_id):
    run(
        "UPDATE tasks SET done = TRUE WHERE id = %s AND user_id = %s",
        (task_id, session["user_id"]),
    )
    return redirect(url_for("tasks"))


@app.route("/tasks/<int:task_id>/delete", methods=["POST"])
@login_required
def delete_task(task_id):
    run(
        "DELETE FROM tasks WHERE id = %s AND user_id = %s",
        (task_id, session["user_id"]),
    )
    return redirect(url_for("tasks"))
