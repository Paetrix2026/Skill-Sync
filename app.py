from flask import Flask, render_template, request, redirect, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash



app = Flask(__name__)
app.secret_key = "skillbridge_secret"

def ensure_project_content_column(conn):
    columns = [row[1] for row in conn.execute("PRAGMA table_info(projects)").fetchall()]
    if "project_content" not in columns:
        conn.execute("ALTER TABLE projects ADD COLUMN project_content TEXT")


def migrate_ratings_table(conn):
    columns = [row[1] for row in conn.execute("PRAGMA table_info(ratings)").fetchall()]
    if "rating" not in columns:
        # Add the new column
        conn.execute("ALTER TABLE ratings ADD COLUMN rating INTEGER")
        # Populate with average of old scores
        conn.execute("""
            UPDATE ratings
            SET rating = ROUND((contribution_score + teamwork_score + skill_score) / 3.0)
            WHERE rating IS NULL
        """)


def db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    try:
        ensure_project_content_column(conn)
        migrate_ratings_table(conn)
    except sqlite3.OperationalError:
        pass
    return conn

# ---------------- HOME ----------------
@app.route("/")
def home():
    return render_template("home.html")

# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        conn = db()
        cur = conn.execute("""
        INSERT INTO users (name, email, password_hash, college, year, branch, bio, goal)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            request.form["name"],
            request.form["email"],
            generate_password_hash(request.form["password"]),
            request.form["college"],
            request.form["year"],
            request.form["branch"],
            request.form["bio"],
            request.form["goal"]
        ))
        conn.commit()
        user_id = cur.lastrowid

        # Insert skills
        skill_names = request.form.getlist("skill_name")
        mastery_levels = request.form.getlist("mastery_level")
        for name, level in zip(skill_names, mastery_levels):
            if name and level:
                conn.execute("""
                INSERT INTO skills (user_id, skill_name, mastery_level)
                VALUES (?, ?, ?)
                """, (user_id, name, level))
        conn.commit()
        conn.close()
        return redirect("/login")
    return render_template("register.html")

# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        conn = db()
        user = conn.execute("SELECT * FROM users WHERE email=?",
                            (request.form["email"],)).fetchone()

        if user and check_password_hash(user["password_hash"], request.form["password"]):
            session["user_id"] = user["id"]
            conn.close()
            return redirect("/dashboard")

    return render_template("login.html")

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    conn = db()
    user = conn.execute("SELECT * FROM users WHERE id=?",
                        (session["user_id"],)).fetchone()

    projects = conn.execute("SELECT * FROM projects").fetchall()

    joined_projects = conn.execute("""
        SELECT p.*
        FROM projects p
        JOIN project_members pm ON p.id = pm.project_id
        WHERE pm.user_id = ?
    """, (session["user_id"],)).fetchall()

    leaderboard = conn.execute("""
        SELECT u.id, u.name,
               ROUND(AVG(r.rating), 2) AS average_rating,
               COUNT(r.id) AS review_count
        FROM users u
        JOIN ratings r ON u.id = r.rated_user_id
        GROUP BY u.id
        ORDER BY average_rating DESC, review_count DESC
        LIMIT 5
    """).fetchall()

    conn.close()
    return render_template("dashboard.html", user=user, projects=projects, joined_projects=joined_projects, leaderboard=leaderboard)

# ---------------- PROFILE ----------------
@app.route("/profile/<int:id>")
def profile(id):
    conn = db()
    user = conn.execute("SELECT * FROM users WHERE id=?", (id,)).fetchone()
    skills = conn.execute("SELECT * FROM skills WHERE user_id=?", (id,)).fetchall()
    completed_projects = conn.execute("""
        SELECT COUNT(DISTINCT p.id) AS completed_count
        FROM project_members pm
        JOIN projects p ON pm.project_id = p.id
        WHERE pm.user_id = ?
          AND p.status = 'completed'
    """, (id,)).fetchone()["completed_count"]
    average_rating = conn.execute("SELECT ROUND(AVG(rating), 2) FROM ratings WHERE rated_user_id=?", (id,)).fetchone()[0] or 0
    conn.close()
    return render_template("profile.html", user=user, skills=skills, completed_projects=completed_projects, average_rating=average_rating)

# ---------------- MARKETPLACE ----------------
@app.route("/marketplace")
def marketplace():
    conn = db()
    projects = conn.execute("SELECT * FROM projects WHERE status='open'").fetchall()
    conn.close()
    return render_template("marketplace.html", projects=projects)

# ---------------- CREATE PROJECT ----------------
@app.route("/create_project", methods=["GET", "POST"])
def create_project():
    if request.method == "POST":
        skill_names = request.form.getlist("skill_name")
        mastery_levels = request.form.getlist("mastery_level")
        required_skills = []
        for name, level in zip(skill_names, mastery_levels):
            if name and level:
                required_skills.append(f"{name}:{level}")

        conn = db()
        conn.execute("""
        INSERT INTO projects (title, description, required_role, required_skills, project_content, lead_id)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (
            request.form["title"],
            request.form["description"],
            request.form["role"],
            ", ".join(required_skills),
            request.form["project_content"],
            session["user_id"]
        ))
        conn.commit()
        conn.close()
        return redirect("/dashboard")

    return render_template("create_project.html")

# ---------------- APPLY ----------------
@app.route("/apply/<int:project_id>", methods=["POST"])
def apply(project_id):
    if "user_id" not in session:
        return redirect("/login")

    conn = db()
    project = conn.execute("SELECT lead_id FROM projects WHERE id=?", (project_id,)).fetchone()
    if not project or project["lead_id"] == session["user_id"]:
        conn.close()
        return redirect("/marketplace")  # Can't apply to own project

    conn.execute("""
    INSERT INTO applications (project_id, user_id, message)
    VALUES (?, ?, ?)
    """, (project_id, session["user_id"], request.form["message"]))
    conn.commit()
    conn.close()
    return redirect("/marketplace")

# ---------------- LEAD DASHBOARD ----------------
@app.route("/lead_dashboard")
def lead_dashboard():
    if "user_id" not in session:
        return redirect("/login")

    conn = db()
    projects = conn.execute("SELECT * FROM projects WHERE lead_id=?",
                            (session["user_id"],)).fetchall()

    applications = conn.execute("""
        SELECT a.*, p.title AS project_title
        FROM applications a
        JOIN projects p ON a.project_id = p.id
        WHERE p.lead_id = ?
        ORDER BY a.id DESC
    """, (session["user_id"],)).fetchall()

    completed_projects = conn.execute("""
        SELECT p.*, pm.user_id AS member_id, u.name AS member_name
        FROM projects p
        JOIN project_members pm ON p.id = pm.project_id
        JOIN users u ON pm.user_id = u.id
        WHERE p.lead_id = ? AND p.status = 'completed'
        ORDER BY p.id
    """, (session["user_id"],)).fetchall()

    ratings = conn.execute("SELECT * FROM ratings WHERE rater_id=?", (session["user_id"],)).fetchall()

    conn.close()
    return render_template("lead_dashboard.html", projects=projects, applications=applications, completed_projects=completed_projects, ratings=ratings)

@app.route("/project/<int:project_id>/finish", methods=["POST"])
def finish_project(project_id):
    if "user_id" not in session:
        return redirect("/login")

    conn = db()
    conn.execute("""
        UPDATE projects
        SET status = 'completed'
        WHERE id = ?
          AND lead_id = ?
    """, (project_id, session["user_id"]))
    conn.commit()
    conn.close()
    return redirect("/lead_dashboard")

@app.route("/rate", methods=["POST"])
def rate():
    if "user_id" not in session:
        return redirect("/login")

    project_id = request.form.get("project_id")
    rated_user_id = request.form.get("rated_user_id")
    rating = request.form.get("rating")
    comment = request.form.get("comment", "")

    if not all([project_id, rated_user_id, rating]):
        return redirect("/lead_dashboard")

    # Check if rater is the lead of the project
    conn = db()
    project = conn.execute("SELECT lead_id FROM projects WHERE id=? AND status='completed'", (project_id,)).fetchone()
    if not project or project["lead_id"] != session["user_id"]:
        return redirect("/lead_dashboard")

    # Check if already rated
    existing = conn.execute("SELECT id FROM ratings WHERE project_id=? AND rater_id=? AND rated_user_id=?", (project_id, session["user_id"], rated_user_id)).fetchone()
    if existing:
        return redirect("/lead_dashboard")

    # Insert rating
    conn.execute("""
        INSERT INTO ratings (project_id, rater_id, rated_user_id, rating, comment)
        VALUES (?, ?, ?, ?, ?)
    """, (project_id, session["user_id"], rated_user_id, int(rating), comment))
    conn.commit()
    conn.close()
    return redirect("/lead_dashboard")

@app.route("/application/<int:application_id>/decision", methods=["POST"])
def application_decision(application_id):
    if "user_id" not in session:
        return redirect("/login")

    status = request.form.get("status")
    if status not in ("accepted", "rejected"):
        return redirect("/lead_dashboard")

    conn = db()
    conn.execute("""
        UPDATE applications
        SET status = ?
        WHERE id = ?
          AND project_id IN (SELECT id FROM projects WHERE lead_id = ?)
    """, (status, application_id, session["user_id"]))

    if status == "accepted":
        conn.execute("""
            INSERT INTO project_members (project_id, user_id, role)
            SELECT a.project_id, a.user_id, p.required_role
            FROM applications a
            JOIN projects p ON a.project_id = p.id
            WHERE a.id = ?
              AND NOT EXISTS (
                  SELECT 1
                  FROM project_members pm
                  WHERE pm.project_id = a.project_id
                    AND pm.user_id = a.user_id
              )
        """, (application_id,))

    conn.commit()
    conn.close()
    return redirect("/lead_dashboard")

# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)