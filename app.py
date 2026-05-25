import csv
import io
import os
import sqlite3
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    Response,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.utils import secure_filename


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database.db"
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {"pdf", "doc", "docx"}

app = Flask(__name__)
app.secret_key = "talenttrack-demo-secret"


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def add_column_if_missing(conn, table, column, definition):
    columns = [row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    if column not in columns:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db():
    conn = get_db_connection()

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            qualification TEXT NOT NULL,
            skills TEXT NOT NULL,
            applied_role TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending',
            offer_status TEXT NOT NULL DEFAULT 'Not Offered',
            resume_filename TEXT,
            notes TEXT
        )
        """
    )
    add_column_if_missing(conn, "candidates", "offer_status", "TEXT NOT NULL DEFAULT 'Not Offered'")
    add_column_if_missing(conn, "candidates", "resume_filename", "TEXT")
    add_column_if_missing(conn, "candidates", "notes", "TEXT")

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS interviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER NOT NULL,
            interview_date TEXT NOT NULL,
            interview_time TEXT NOT NULL,
            mode TEXT NOT NULL,
            interviewer TEXT NOT NULL,
            result TEXT NOT NULL DEFAULT 'Scheduled',
            technical_score INTEGER DEFAULT 0,
            communication_score INTEGER DEFAULT 0,
            feedback TEXT,
            FOREIGN KEY (candidate_id) REFERENCES candidates (id)
        )
        """
    )
    add_column_if_missing(conn, "interviews", "technical_score", "INTEGER DEFAULT 0")
    add_column_if_missing(conn, "interviews", "communication_score", "INTEGER DEFAULT 0")
    add_column_if_missing(conn, "interviews", "feedback", "TEXT")

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS employee_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_name TEXT NOT NULL,
            employee_id TEXT NOT NULL,
            department TEXT NOT NULL,
            joining_date TEXT NOT NULL,
            aadhaar_submitted TEXT NOT NULL,
            pan_submitted TEXT NOT NULL,
            resume_submitted TEXT NOT NULL,
            certificates_submitted TEXT NOT NULL
        )
        """
    )

    conn.commit()
    conn.close()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped_view


def get_dashboard_stats():
    conn = get_db_connection()

    total_candidates = conn.execute("SELECT COUNT(*) FROM candidates").fetchone()[0]
    selected = conn.execute("SELECT COUNT(*) FROM candidates WHERE status = 'Selected'").fetchone()[0]
    shortlisted = conn.execute("SELECT COUNT(*) FROM candidates WHERE status = 'Shortlisted'").fetchone()[0]
    rejected = conn.execute("SELECT COUNT(*) FROM candidates WHERE status = 'Rejected'").fetchone()[0]
    offered = conn.execute(
        "SELECT COUNT(*) FROM candidates WHERE offer_status IN ('Offered', 'Offer Accepted', 'Joined')"
    ).fetchone()[0]
    scheduled_interviews = conn.execute("SELECT COUNT(*) FROM interviews").fetchone()[0]
    completed_documents = conn.execute(
        """
        SELECT COUNT(*) FROM employee_documents
        WHERE aadhaar_submitted = 'Yes'
          AND pan_submitted = 'Yes'
          AND resume_submitted = 'Yes'
          AND certificates_submitted = 'Yes'
        """
    ).fetchone()[0]
    total_documents = conn.execute("SELECT COUNT(*) FROM employee_documents").fetchone()[0]
    pending_documents = conn.execute(
        """
        SELECT COUNT(*) FROM employee_documents
        WHERE aadhaar_submitted = 'No'
           OR pan_submitted = 'No'
           OR resume_submitted = 'No'
           OR certificates_submitted = 'No'
        """
    ).fetchone()[0]

    conn.close()

    return {
        "total_candidates": total_candidates,
        "shortlisted": shortlisted,
        "selected": selected,
        "rejected": rejected,
        "offered": offered,
        "scheduled_interviews": scheduled_interviews,
        "pending_documents": pending_documents,
        "conversion_rate": round((selected / total_candidates) * 100) if total_candidates else 0,
        "document_completion": round((completed_documents / total_documents) * 100) if total_documents else 0,
    }


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        if username == "admin" and password == "admin123":
            session["logged_in"] = True
            session["username"] = username
            return redirect(url_for("index"))

        flash("Invalid username or password")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def index():
    return render_template("index.html", **get_dashboard_stats())


@app.route("/api/dashboard-stats")
@login_required
def dashboard_stats():
    return jsonify(get_dashboard_stats())


@app.route("/add-candidate", methods=["GET", "POST"])
@login_required
def add_candidate():
    if request.method == "POST":
        resume_filename = None
        resume = request.files.get("resume")

        if resume and resume.filename:
            if not allowed_file(resume.filename):
                flash("Resume must be PDF, DOC, or DOCX")
                return redirect(url_for("add_candidate"))

            safe_name = secure_filename(resume.filename)
            resume_filename = f"{request.form['phone']}_{safe_name}"
            resume.save(UPLOAD_DIR / resume_filename)

        conn = get_db_connection()
        conn.execute(
            """
            INSERT INTO candidates
            (name, email, phone, qualification, skills, applied_role, status, offer_status, resume_filename, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                request.form["name"],
                request.form["email"],
                request.form["phone"],
                request.form["qualification"],
                request.form["skills"],
                request.form["applied_role"],
                request.form["status"],
                request.form["offer_status"],
                resume_filename,
                request.form["notes"],
            ),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("candidates"))

    return render_template("add_candidate.html")


@app.route("/candidates")
@login_required
def candidates():
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()
    offer_status = request.args.get("offer_status", "").strip()

    query = "SELECT * FROM candidates WHERE 1 = 1"
    params = []

    if search:
        query += """
            AND (
                name LIKE ?
                OR email LIKE ?
                OR phone LIKE ?
                OR qualification LIKE ?
                OR skills LIKE ?
                OR applied_role LIKE ?
            )
        """
        keyword = f"%{search}%"
        params.extend([keyword, keyword, keyword, keyword, keyword, keyword])

    if status:
        query += " AND status = ?"
        params.append(status)

    if offer_status:
        query += " AND offer_status = ?"
        params.append(offer_status)

    query += " ORDER BY id DESC"

    conn = get_db_connection()
    rows = conn.execute(query, params).fetchall()
    conn.close()

    return render_template(
        "candidates.html",
        candidates=rows,
        search=search,
        selected_status=status,
        selected_offer_status=offer_status,
    )


@app.route("/edit-candidate/<int:candidate_id>", methods=["GET", "POST"])
@login_required
def edit_candidate(candidate_id):
    conn = get_db_connection()
    candidate = conn.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,)).fetchone()

    if candidate is None:
        conn.close()
        return redirect(url_for("candidates"))

    if request.method == "POST":
        resume_filename = candidate["resume_filename"]
        resume = request.files.get("resume")

        if resume and resume.filename:
            if not allowed_file(resume.filename):
                flash("Resume must be PDF, DOC, or DOCX")
                conn.close()
                return redirect(url_for("edit_candidate", candidate_id=candidate_id))

            safe_name = secure_filename(resume.filename)
            resume_filename = f"{request.form['phone']}_{safe_name}"
            resume.save(UPLOAD_DIR / resume_filename)

        conn.execute(
            """
            UPDATE candidates
            SET name = ?, email = ?, phone = ?, qualification = ?, skills = ?,
                applied_role = ?, status = ?, offer_status = ?, resume_filename = ?, notes = ?
            WHERE id = ?
            """,
            (
                request.form["name"],
                request.form["email"],
                request.form["phone"],
                request.form["qualification"],
                request.form["skills"],
                request.form["applied_role"],
                request.form["status"],
                request.form["offer_status"],
                resume_filename,
                request.form["notes"],
                candidate_id,
            ),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("candidates"))

    conn.close()
    return render_template("edit_candidate.html", candidate=candidate)


@app.route("/delete-candidate/<int:candidate_id>", methods=["POST"])
@login_required
def delete_candidate(candidate_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM interviews WHERE candidate_id = ?", (candidate_id,))
    conn.execute("DELETE FROM candidates WHERE id = ?", (candidate_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("candidates"))


@app.route("/update-candidate-status/<int:candidate_id>", methods=["POST"])
@login_required
def update_candidate_status(candidate_id):
    conn = get_db_connection()
    conn.execute(
        "UPDATE candidates SET status = ?, offer_status = ? WHERE id = ?",
        (request.form["status"], request.form["offer_status"], candidate_id),
    )
    conn.commit()
    conn.close()
    return redirect(url_for("candidates"))


@app.route("/uploads/<filename>")
@login_required
def uploaded_resume(filename):
    return send_from_directory(UPLOAD_DIR, filename)


@app.route("/export-candidates")
@login_required
def export_candidates():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM candidates ORDER BY id DESC").fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        ["Name", "Email", "Phone", "Qualification", "Skills", "Applied Role", "Status", "Offer Status", "Notes"]
    )

    for row in rows:
        writer.writerow(
            [
                row["name"],
                row["email"],
                row["phone"],
                row["qualification"],
                row["skills"],
                row["applied_role"],
                row["status"],
                row["offer_status"],
                row["notes"] or "",
            ]
        )

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=talent_pipeline.csv"},
    )


@app.route("/schedule-interview", methods=["GET", "POST"])
@login_required
def schedule_interview():
    conn = get_db_connection()

    if request.method == "POST":
        conn.execute(
            """
            INSERT INTO interviews
            (candidate_id, interview_date, interview_time, mode, interviewer, result,
             technical_score, communication_score, feedback)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                request.form["candidate_id"],
                request.form["interview_date"],
                request.form["interview_time"],
                request.form["mode"],
                request.form["interviewer"],
                request.form["result"],
                request.form["technical_score"],
                request.form["communication_score"],
                request.form["feedback"],
            ),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("schedule_interview"))

    candidates_list = conn.execute("SELECT id, name, applied_role FROM candidates ORDER BY name").fetchall()
    interviews = conn.execute(
        """
        SELECT interviews.*, candidates.name AS candidate_name
        FROM interviews
        JOIN candidates ON candidates.id = interviews.candidate_id
        ORDER BY interviews.id DESC
        """
    ).fetchall()
    conn.close()

    return render_template("interview.html", candidates=candidates_list, interviews=interviews)


@app.route("/update-interview-result/<int:interview_id>", methods=["POST"])
@login_required
def update_interview_result(interview_id):
    conn = get_db_connection()
    conn.execute(
        """
        UPDATE interviews
        SET result = ?, technical_score = ?, communication_score = ?, feedback = ?
        WHERE id = ?
        """,
        (
            request.form["result"],
            request.form["technical_score"],
            request.form["communication_score"],
            request.form["feedback"],
            interview_id,
        ),
    )
    conn.commit()
    conn.close()
    return redirect(url_for("schedule_interview"))


@app.route("/documents", methods=["GET", "POST"])
@login_required
def documents():
    if request.method == "POST":
        conn = get_db_connection()
        conn.execute(
            """
            INSERT INTO employee_documents
            (employee_name, employee_id, department, joining_date,
             aadhaar_submitted, pan_submitted, resume_submitted, certificates_submitted)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                request.form["employee_name"],
                request.form["employee_id"],
                request.form["department"],
                request.form["joining_date"],
                request.form["aadhaar_submitted"],
                request.form["pan_submitted"],
                request.form["resume_submitted"],
                request.form["certificates_submitted"],
            ),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("documents"))

    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM employee_documents ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("documents.html", documents=rows)


@app.route("/reports")
@login_required
def reports():
    conn = get_db_connection()
    candidate_status = conn.execute("SELECT status, COUNT(*) AS count FROM candidates GROUP BY status").fetchall()
    offer_status = conn.execute("SELECT offer_status, COUNT(*) AS count FROM candidates GROUP BY offer_status").fetchall()
    interview_status = conn.execute("SELECT result, COUNT(*) AS count FROM interviews GROUP BY result").fetchall()
    document_rows = conn.execute("SELECT * FROM employee_documents").fetchall()
    conn.close()

    return render_template(
        "reports.html",
        candidate_status=candidate_status,
        offer_status=offer_status,
        interview_status=interview_status,
        document_rows=document_rows,
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
