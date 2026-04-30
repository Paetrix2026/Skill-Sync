import sqlite3

conn = sqlite3.connect("database.db")
cur = conn.cursor()



# SKILLS
cur.execute("""
CREATE TABLE skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    skill_name TEXT,
    mastery_level TEXT
)
""")

# PROJECTS
cur.execute("""
CREATE TABLE projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    description TEXT,
    required_role TEXT,
    required_skills TEXT,
    project_content TEXT,
    progress_percentage INTEGER DEFAULT 0,
    lead_id INTEGER,
    status TEXT DEFAULT 'open',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

# PROJECT MEMBERS
cur.execute("""
CREATE TABLE project_members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    user_id INTEGER,
    role TEXT,
    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

# APPLICATIONS
cur.execute("""
CREATE TABLE applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    user_id INTEGER,
    message TEXT,
    status TEXT DEFAULT 'pending'
)
""")

# RATINGS
cur.execute("""
CREATE TABLE ratings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    rater_id INTEGER,
    rated_user_id INTEGER,
    rating INTEGER,
    comment TEXT
)
""")

conn.commit()
conn.close()

print("FULL DATABASE READY 🚀")