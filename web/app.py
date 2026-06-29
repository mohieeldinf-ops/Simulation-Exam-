import os
import re
import json
import secrets
import sqlite3
import random
from datetime import datetime
from functools import wraps

from flask import (
    Flask, request, redirect, url_for, render_template, session, flash, abort, send_from_directory
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from parser import parse_pdf

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# DATA_DIR is configurable so Railway/Render/Fly volumes can be mounted to it.
# Locally it falls back to the project folder.
DATA_DIR = os.environ.get("ORASPARK_DATA_DIR", BASE_DIR)
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
DB_PATH = os.path.join(DATA_DIR, "exams.db")

os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("ORASPARK_SECRET", "change-me-in-prod-" + secrets.token_hex(16))
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20 MB

ADMIN_PASSWORD = os.environ.get("ORASPARK_ADMIN_PASSWORD", "oraspark2026")
ADMIN_PASSWORD_HASH = generate_password_hash(ADMIN_PASSWORD)


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS exams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            pdf_filename TEXT,
            num_questions INTEGER DEFAULT 0,
            time_minutes INTEGER DEFAULT 30,
            pass_mark INTEGER DEFAULT 70,
            shuffle INTEGER DEFAULT 1,
            allowed_emails TEXT DEFAULT '',
            questions_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER NOT NULL,
            student_email TEXT NOT NULL,
            score REAL NOT NULL,
            correct INTEGER NOT NULL,
            total INTEGER NOT NULL,
            passed INTEGER NOT NULL,
            duration_seconds INTEGER,
            answers_json TEXT,
            submitted_at TEXT NOT NULL,
            FOREIGN KEY (exam_id) REFERENCES exams(id)
        );
        """)


init_db()


def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin_login", next=request.path))
        return fn(*args, **kwargs)
    return wrapped


def get_exam_by_token(token):
    with db() as conn:
        row = conn.execute("SELECT * FROM exams WHERE token = ?", (token,)).fetchone()
    return row


def get_exam_by_id(exam_id):
    with db() as conn:
        row = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
    return row


EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def _norm_email(s):
    return (s or "").strip().lower()


def is_valid_email(s):
    return bool(EMAIL_RE.match(_norm_email(s)))


def email_allowed(exam_row, email):
    raw = (exam_row["allowed_emails"] or "").strip()
    if not raw:
        return True
    typed = _norm_email(email)
    if not typed:
        return False
    allowed = {_norm_email(ln) for ln in raw.splitlines() if ln.strip()}
    return typed in allowed


# ───── Public landing ─────
@app.route("/")
def index():
    return render_template("index.html")


# ───── Admin ─────
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        pw = request.form.get("password", "")
        if check_password_hash(ADMIN_PASSWORD_HASH, pw):
            session["is_admin"] = True
            flash("Signed in successfully", "success")
            return redirect(request.args.get("next") or url_for("admin_dashboard"))
        flash("Wrong password — try again", "error")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("index"))


@app.route("/admin")
@admin_required
def admin_dashboard():
    with db() as conn:
        rows = conn.execute("""
            SELECT e.*, COUNT(a.id) AS attempts_count
            FROM exams e LEFT JOIN attempts a ON a.exam_id = e.id
            GROUP BY e.id ORDER BY e.created_at DESC
        """).fetchall()
    return render_template("admin_dashboard.html", exams=rows)


@app.route("/admin/exam/new", methods=["GET", "POST"])
@admin_required
def admin_new_exam():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        time_min = int(request.form.get("time_minutes", 30))
        pass_mark = int(request.form.get("pass_mark", 70))
        num_questions = int(request.form.get("num_questions", 0))
        shuffle = 1 if request.form.get("shuffle") else 0
        allowed = request.form.get("allowed_emails", "").strip()

        pdf = request.files.get("pdf")
        if not name or not pdf or not pdf.filename:
            flash("Exam name and PDF file are required", "error")
            return redirect(url_for("admin_new_exam"))

        filename = secure_filename(f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{pdf.filename}")
        pdf_path = os.path.join(UPLOAD_DIR, filename)
        pdf.save(pdf_path)

        try:
            questions = parse_pdf(pdf_path)
        except Exception as e:
            flash(f"Could not read PDF: {e}", "error")
            os.remove(pdf_path)
            return redirect(url_for("admin_new_exam"))

        if not questions:
            flash("No questions found in this PDF. Check the format (Q1. ... A. ... ✔ Correct Answer: X).", "error")
            os.remove(pdf_path)
            return redirect(url_for("admin_new_exam"))

        token = secrets.token_urlsafe(12)
        with db() as conn:
            conn.execute("""
                INSERT INTO exams (token, name, pdf_filename, num_questions, time_minutes, pass_mark,
                                    shuffle, allowed_emails, questions_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                token, name, filename, num_questions, time_min, pass_mark,
                shuffle, allowed, json.dumps(questions), datetime.utcnow().isoformat()
            ))
        flash(f"Exam created with {len(questions)} questions parsed", "success")
        return redirect(url_for("admin_exam_detail", token=token))

    return render_template("admin_new_exam.html")


@app.route("/admin/exam/<token>")
@admin_required
def admin_exam_detail(token):
    exam = get_exam_by_token(token)
    if not exam:
        abort(404)
    with db() as conn:
        attempts = conn.execute(
            "SELECT * FROM attempts WHERE exam_id = ? ORDER BY submitted_at DESC", (exam["id"],)
        ).fetchall()
    questions = json.loads(exam["questions_json"])
    share_url = url_for("student_start", token=token, _external=True)
    return render_template("admin_exam_detail.html", exam=exam, attempts=attempts,
                           question_count=len(questions), share_url=share_url)


@app.route("/admin/exam/<token>/edit", methods=["GET", "POST"])
@admin_required
def admin_exam_edit(token):
    exam = get_exam_by_token(token)
    if not exam:
        abort(404)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        time_min = int(request.form.get("time_minutes", 30))
        pass_mark = int(request.form.get("pass_mark", 70))
        num_questions = int(request.form.get("num_questions", 0))
        shuffle = 1 if request.form.get("shuffle") else 0
        allowed = request.form.get("allowed_emails", "").strip()

        if not name:
            flash("Exam name is required", "error")
            return redirect(url_for("admin_exam_edit", token=token))

        questions_json = exam["questions_json"]
        pdf_filename = exam["pdf_filename"]

        pdf = request.files.get("pdf")
        if pdf and pdf.filename:
            new_filename = secure_filename(f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{pdf.filename}")
            new_path = os.path.join(UPLOAD_DIR, new_filename)
            pdf.save(new_path)
            try:
                questions = parse_pdf(new_path)
            except Exception as e:
                flash(f"Could not read new PDF: {e}", "error")
                os.remove(new_path)
                return redirect(url_for("admin_exam_edit", token=token))
            if not questions:
                flash("No questions found in the new PDF. Existing questions kept.", "error")
                os.remove(new_path)
            else:
                if pdf_filename:
                    try:
                        os.remove(os.path.join(UPLOAD_DIR, pdf_filename))
                    except OSError:
                        pass
                pdf_filename = new_filename
                questions_json = json.dumps(questions)

        with db() as conn:
            conn.execute("""
                UPDATE exams SET name=?, pdf_filename=?, num_questions=?, time_minutes=?,
                                 pass_mark=?, shuffle=?, allowed_emails=?, questions_json=?
                WHERE id=?
            """, (name, pdf_filename, num_questions, time_min, pass_mark,
                  shuffle, allowed, questions_json, exam["id"]))
        flash("Exam updated", "success")
        return redirect(url_for("admin_exam_detail", token=token))

    questions = json.loads(exam["questions_json"])
    return render_template("admin_exam_edit.html", exam=exam, question_count=len(questions))


@app.route("/admin/exam/<token>/delete", methods=["POST"])
@admin_required
def admin_exam_delete(token):
    exam = get_exam_by_token(token)
    if not exam:
        abort(404)
    with db() as conn:
        conn.execute("DELETE FROM attempts WHERE exam_id = ?", (exam["id"],))
        conn.execute("DELETE FROM exams WHERE id = ?", (exam["id"],))
    if exam["pdf_filename"]:
        try:
            os.remove(os.path.join(UPLOAD_DIR, exam["pdf_filename"]))
        except OSError:
            pass
    flash("Exam deleted", "success")
    return redirect(url_for("admin_dashboard"))


# ───── Student ─────
@app.route("/exam/<token>", methods=["GET", "POST"])
def student_start(token):
    exam = get_exam_by_token(token)
    if not exam:
        abort(404)
    if request.method == "POST":
        email = _norm_email(request.form.get("email", ""))
        if not email:
            flash("Enter your email to start", "error")
            return redirect(url_for("student_start", token=token))
        if not is_valid_email(email):
            flash("That doesn't look like a valid email address", "error")
            return redirect(url_for("student_start", token=token))
        if not email_allowed(exam, email):
            flash("This email is not registered for this exam. Contact your instructor.", "error")
            return redirect(url_for("student_start", token=token))

        questions = json.loads(exam["questions_json"])
        if exam["shuffle"]:
            random.shuffle(questions)
        if exam["num_questions"] and exam["num_questions"] > 0:
            questions = questions[:exam["num_questions"]]

        session[f"exam_{token}"] = {
            "email": email,
            "questions": questions,
            "started_at": datetime.utcnow().isoformat(),
            "answers": {},
        }
        return redirect(url_for("student_take", token=token))

    return render_template("student_start.html", exam=exam)


@app.route("/exam/<token>/take")
def student_take(token):
    exam = get_exam_by_token(token)
    if not exam:
        abort(404)
    state = session.get(f"exam_{token}")
    if not state:
        return redirect(url_for("student_start", token=token))
    return render_template("student_take.html", exam=exam, state=state)


@app.route("/exam/<token>/submit", methods=["POST"])
def student_submit(token):
    exam = get_exam_by_token(token)
    if not exam:
        abort(404)
    state = session.get(f"exam_{token}")
    if not state:
        return redirect(url_for("student_start", token=token))

    payload = request.get_json(silent=True) or {}
    answers = payload.get("answers", {})

    questions = state["questions"]
    correct = 0
    review = []
    for i, q in enumerate(questions):
        ua = answers.get(str(i), "")
        is_right = (ua == q["answer"])
        if is_right:
            correct += 1
        review.append({
            "index": i,
            "text": q["text"],
            "domain": q.get("domain"),
            "options": q["options"],
            "user_answer": ua,
            "correct_answer": q["answer"],
            "is_right": is_right,
        })
    total = len(questions)
    score = (correct / total * 100) if total else 0
    passed = score >= exam["pass_mark"]

    started = datetime.fromisoformat(state["started_at"])
    duration = int((datetime.utcnow() - started).total_seconds())

    with db() as conn:
        cur = conn.execute("""
            INSERT INTO attempts (exam_id, student_email, score, correct, total, passed,
                                  duration_seconds, answers_json, submitted_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (exam["id"], state["email"], score, correct, total, int(passed),
              duration, json.dumps(answers), datetime.utcnow().isoformat()))
        attempt_id = cur.lastrowid

    session[f"result_{token}"] = {
        "attempt_id": attempt_id,
        "email": state["email"],
        "score": score,
        "correct": correct,
        "total": total,
        "passed": passed,
        "review": review,
    }
    session.pop(f"exam_{token}", None)
    return {"redirect": url_for("student_result", token=token)}


@app.route("/exam/<token>/result")
def student_result(token):
    exam = get_exam_by_token(token)
    if not exam:
        abort(404)
    result = session.get(f"result_{token}")
    if not result:
        return redirect(url_for("student_start", token=token))
    return render_template("student_result.html", exam=exam, result=result)


@app.route("/static/logo")
def serve_logo():
    parent_logo = os.path.join(os.path.dirname(BASE_DIR), "oraspark_logo.png")
    local_logo = os.path.join(BASE_DIR, "static", "oraspark_logo.png")
    if os.path.isfile(local_logo):
        return send_from_directory(os.path.join(BASE_DIR, "static"), "oraspark_logo.png")
    if os.path.isfile(parent_logo):
        return send_from_directory(os.path.dirname(BASE_DIR), "oraspark_logo.png")
    abort(404)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"\nOraSpark Exam Simulator (web)\n  Admin: http://127.0.0.1:{port}/admin/login\n  Admin password: {ADMIN_PASSWORD}\n")
    app.run(host="0.0.0.0", port=port, debug=False)
