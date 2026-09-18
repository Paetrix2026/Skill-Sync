# Skill-Sync (Nexus)

A real-time student project matchmaking platform that connects students to teammates and projects based on skills, built for Hack Summit 2026 (PAETRIX) at PACE College, Mangalore.

## Problem

Finding the right teammates for a hackathon or academic project is usually word-of-mouth and slow. Skill-Sync matches students by skill set and project interest so teams form faster and with better-fit members.

## Features

- User profiles with listed skills and interests
- Real-time matchmaking and notifications via WebSockets
- AI-assisted match suggestions powered by the Claude API
- Persistent user and project data in MySQL

## Tech Stack

- **Backend:** Flask, Flask-SocketIO
- **Database:** MySQL
- **AI:** Claude API (match reasoning/suggestions)
- **Frontend:** HTML/CSS/JS (Flask templates)

## Setup

```bash
git clone https://github.com/Paetrix2026/Skill-Sync.git
cd Skill-Sync
pip install -r requirements.txt
python init_db.py
python app.py
```

## Status

Built during Hack Summit 2026. Actively maintained — planned upgrades include improved match scoring and a cleaner UI.

## Author

Muhammad Lisaan — CSE (IoT & Cybersecurity incl. Blockchain), PACE College, Mangalore
add README
