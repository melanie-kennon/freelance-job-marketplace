"""
WorkBridge — Freelance Job Marketplace (DEMO)
Flask + Python + SQLite only. No real payments, no real users.
All sample data is fictional. Any payment button is a demo only.
"""
import os
import sqlite3
from datetime import datetime
from functools import wraps

from flask import (
    Flask, g, render_template, request, redirect,
    url_for, session, flash, abort,
)

app = Flask(__name__)
app.secret_key = "workbridge-demo-secret-key"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "workbridge.db")

CATEGORIES = [
    "Web Development", "Python Development", "Design",
    "Data & Excel", "Writing", "Support",
]
MILESTONE_STEPS = ["Funded", "In Progress", "Submitted", "Approved", "Paid"]
DEMO_LOGINS = {
    "client@work.com": "client123",
    "freelancer@work.com": "freelancer123",
    "admin@work.com": "admin123",
}


# ---------------------------------------------------------------- database
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create tables and seed fictional demo data (idempotent)."""
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.executescript("""
        DROP TABLE IF EXISTS reviews;
        DROP TABLE IF EXISTS messages;
        DROP TABLE IF EXISTS milestones;
        DROP TABLE IF EXISTS contracts;
        DROP TABLE IF EXISTS proposals;
        DROP TABLE IF EXISTS disputes;
        DROP TABLE IF EXISTS jobs;
        DROP TABLE IF EXISTS users;

        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            phone TEXT,
            skills TEXT,
            rating REAL DEFAULT 0,
            bio TEXT
        );
        CREATE TABLE jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            budget REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open',
            client_id INTEGER NOT NULL,
            created TEXT NOT NULL,
            approved INTEGER DEFAULT 1
        );
        CREATE TABLE proposals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER NOT NULL,
            freelancer_id INTEGER NOT NULL,
            cover_letter TEXT NOT NULL,
            bid REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending',
            created TEXT NOT NULL
        );
        CREATE TABLE contracts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER NOT NULL,
            freelancer_id INTEGER NOT NULL,
            client_id INTEGER NOT NULL,
            total REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'Active',
            created TEXT NOT NULL
        );
        CREATE TABLE milestones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            amount REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'Funded'
        );
        CREATE TABLE messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_id INTEGER NOT NULL,
            sender_id INTEGER NOT NULL,
            body TEXT NOT NULL,
            created TEXT NOT NULL
        );
        CREATE TABLE reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_id INTEGER NOT NULL,
            reviewer_id INTEGER NOT NULL,
            reviewee_id INTEGER NOT NULL,
            rating INTEGER NOT NULL,
            comment TEXT NOT NULL
        );
        CREATE TABLE disputes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_id INTEGER NOT NULL,
            raised_by INTEGER NOT NULL,
            reason TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open'
        );
    """)

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    users = [
        # demo accounts (ids 1-3)
        ("Dana Client", "client@work.com", "client123", "client",
         "(336) 555-0101", "", 0, "Small business owner posting demo projects."),
        ("Felix Freelancer", "freelancer@work.com", "freelancer123", "freelancer",
         "(336) 555-0102", "Python, Flask, SQLite", 4.8,
         "Python developer building trackers and dashboards."),
        ("Amy Admin", "admin@work.com", "admin123", "admin",
         "(336) 555-0103", "", 0, "WorkBridge demo administrator."),
        # extra clients (ids 4-6)
        ("Baker's Corner Cafe", "bakers@demo-mail.com", "demo123", "client",
         "(336) 555-0104", "", 0, "Local cafe needing a website and menu updates."),
        ("Greenfield Realty", "greenfield@demo-mail.com", "demo123", "client",
         "(336) 555-0105", "", 0, "Property company needing data tools."),
        ("Northside Fitness", "northside@demo-mail.com", "demo123", "client",
         "(336) 555-0106", "", 0, "Gym needing a member tracker."),
        # extra freelancers (ids 7-11)
        ("Priya Patel", "priya@demo-mail.com", "demo123", "freelancer",
         "(336) 555-0107", "Web Design, HTML, CSS", 4.9,
         "Web designer with 5 years of experience."),
        ("Marcus Webb", "marcus@demo-mail.com", "demo123", "freelancer",
         "(336) 555-0108", "Python, Excel, Data", 4.7,
         "Data analyst and Python developer."),
        ("Sofia Reyes", "sofia@demo-mail.com", "demo123", "freelancer",
         "(336) 555-0109", "Writing, Editing", 5.0,
         "Freelance writer and editor."),
        ("Jordan Lee", "jordan@demo-mail.com", "demo123", "freelancer",
         "(336) 555-0110", "UI Design, Figma", 4.6,
         "UI designer focused on mobile apps."),
        ("Tara Nguyen", "tara@demo-mail.com", "demo123", "freelancer",
         "(336) 555-0111", "Python, Flask, Support", 4.8,
         "Support specialist and Python developer."),
    ]
    db.executemany(
        "INSERT INTO users (name, email, password, role, phone, skills, rating, bio)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)", users)

    jobs = [
        ("Build a Small Business Website", "A 5-page website for a local cafe with a menu, contact form and photo gallery.",
         "Web Development", 3200, "In Progress", 1, now),
        ("Python Data Tracker with SQLite", "A desktop tracker app in Python with an SQLite database and Excel export.",
         "Python Development", 2800, "In Progress", 4, now),
        ("Logo and Brand Kit Design", "A logo plus a simple brand kit: colours, fonts and social media sizes.",
         "Design", 1500, "Open", 1, now),
        ("Excel Sales Dashboard", "A sales dashboard in Excel with charts, monthly totals and a summary sheet.",
         "Data & Excel", 2500, "Completed", 5, now),
        ("Help Desk Ticket System", "A small web ticket system with login, ticket list and status updates.",
         "Web Development", 1900, "Completed", 6, now),
        ("Blog Articles (10 Articles)", "Ten short blog articles about small business bookkeeping, 500 words each.",
         "Writing", 750, "Open", 4, now),
        ("Mobile App UI Mockups", "UI mockups for a fitness class booking app, 8 screens in Figma.",
         "Design", 2750, "In Progress", 6, now),
        ("Customer Support Email Templates", "A set of 12 friendly email templates for order and delivery questions.",
         "Writing", 600, "Open", 5, now),
    ]
    db.executemany(
        "INSERT INTO jobs (title, description, category, budget, status, client_id, created)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)", jobs)

    proposals = [
        (1, 2, "I build Flask websites with SQLite and can deliver in 2 weeks.", 3100),
        (1, 7, "I can design and build this site with a clean, modern look.", 3200),
        (2, 2, "I have built several Python trackers with Excel export.", 2700),
        (2, 8, "Data tracking is my main skill — I can start this week.", 2800),
        (3, 7, "Logo and brand kits are my specialty, 12 past projects.", 1400),
        (3, 10, "I can deliver a full brand kit in 7 days.", 1500),
        (4, 8, "I build Excel dashboards with charts and pivot tables.", 2400),
        (4, 11, "Excel dashboards are my daily work, happy to help.", 2500),
        (5, 2, "I built a similar ticket system for my last client.", 1850),
        (5, 11, "Flask and SQLite ticket system — I can build this.", 1900),
        (7, 10, "Mobile UI is my focus, 8 screens in Figma in 10 days.", 2700),
        (6, 9, "I write clear business blog posts, 500 words each.", 700),
    ]
    db.executemany(
        "INSERT INTO proposals (job_id, freelancer_id, cover_letter, bid, created)"
        " VALUES (?, ?, ?, ?, ?)",
        [(j, f, c, b, now) for (j, f, c, b) in proposals])

    # 5 contracts — total demo contract value: $13,150
    contracts = [
        (1, 2, 1, 3200, "Active"),
        (2, 8, 4, 2800, "Active"),
        (4, 8, 5, 2500, "Completed"),
        (5, 11, 6, 1900, "Completed"),
        (7, 10, 6, 2750, "Active"),
    ]
    db.executemany(
        "INSERT INTO contracts (job_id, freelancer_id, client_id, total, status, created)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        [(j, f, c, t, s, now) for (j, f, c, t, s) in contracts])

    milestones = [
        # contract 1 — $3,200
        (1, "Homepage and layout", 1200, "Paid"),
        (1, "Menu and contact pages", 1000, "Approved"),
        (1, "Final review and launch", 1000, "In Progress"),
        # contract 2 — $2,800
        (2, "Database design", 900, "Paid"),
        (2, "Tracker app build", 1100, "Submitted"),
        (2, "Excel export and testing", 800, "Funded"),
        # contract 3 — $2,500
        (3, "Dashboard layout", 1200, "Paid"),
        (3, "Charts and summary", 1300, "Paid"),
        # contract 4 — $1,900
        (4, "Ticket system build", 1000, "Paid"),
        (4, "Login and testing", 900, "Paid"),
        # contract 5 — $2,750
        (5, "Wireframes (4 screens)", 1000, "Approved"),
        (5, "Mockups (8 screens)", 1750, "In Progress"),
    ]
    db.executemany(
        "INSERT INTO milestones (contract_id, title, amount, status) VALUES (?, ?, ?, ?)",
        milestones)

    messages = [
        (1, 1, "Hi Felix, the homepage looks great — can we add the lunch menu?", now),
        (1, 2, "Of course, I will add it to the menu page today.", now),
        (2, 4, "Database design is done, moving on to the tracker screens.", now),
        (2, 8, "Sounds good, let me know when I can test it.", now),
        (5, 6, "The first 4 screens look clean. Keep going!", now),
    ]
    db.executemany(
        "INSERT INTO messages (contract_id, sender_id, body, created) VALUES (?, ?, ?, ?)",
        messages)

    reviews = [
        (3, 5, 8, 5, "Great dashboard — clear charts and easy to use. Would hire again."),
        (3, 8, 5, 5, "Clear brief and quick replies. A pleasure to work with."),
        (4, 6, 11, 5, "Ticket system works perfectly and was delivered on time."),
    ]
    db.executemany(
        "INSERT INTO reviews (contract_id, reviewer_id, reviewee_id, rating, comment)"
        " VALUES (?, ?, ?, ?, ?)", reviews)

    disputes = [
        (2, 4, "Freelancer asked for extra time on the tracker build.", "Open"),
        (1, 1, "Client asked for a menu change after approval.", "Resolved"),
    ]
    db.executemany(
        "INSERT INTO disputes (contract_id, raised_by, reason, status) VALUES (?, ?, ?, ?)",
        disputes)

    # Mark the hired proposals as accepted
    db.execute("UPDATE proposals SET status='Accepted' WHERE id IN (1, 4, 7, 10, 11)")
    db.commit()
    db.close()


def ensure_db():
    if not os.path.exists(DB_PATH):
        init_db()


# ---------------------------------------------------------------- helpers
def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    return get_db().execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            flash("Please log in first (use a demo login).")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


def role_required(*roles):
    def deco(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = current_user()
            if not user:
                flash("Please log in first (use a demo login).")
                return redirect(url_for("login"))
            if user["role"] not in roles:
                abort(403)
            return fn(*args, **kwargs)
        return wrapper
    return deco


def stars(rating):
    return "★" * int(round(rating)) + "☆" * (5 - int(round(rating)))


app.jinja_env.globals["stars"] = stars
app.jinja_env.globals["milestone_steps"] = MILESTONE_STEPS


@app.context_processor
def inject_user():
    return {"user": current_user()}


# ---------------------------------------------------------------- routes
@app.route("/")
def index():
    db = get_db()
    stats = {
        "jobs": db.execute("SELECT COUNT(*) c FROM jobs").fetchone()["c"],
        "freelancers": db.execute("SELECT COUNT(*) c FROM users WHERE role='freelancer'").fetchone()["c"],
        "contracts": db.execute("SELECT COUNT(*) c FROM contracts").fetchone()["c"],
        "value": db.execute("SELECT COALESCE(SUM(total),0) t FROM contracts").fetchone()["t"],
    }
    featured = db.execute(
        "SELECT j.*, u.name AS client_name FROM jobs j JOIN users u ON u.id = j.client_id"
        " WHERE j.status = 'Open' ORDER BY j.id LIMIT 6").fetchall()
    return render_template("index.html", stats=stats, featured=featured)


@app.route("/jobs")
def job_list():
    db = get_db()
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "")
    min_budget = request.args.get("min_budget", "")
    max_budget = request.args.get("max_budget", "")
    sql = ("SELECT j.*, u.name AS client_name FROM jobs j"
           " JOIN users u ON u.id = j.client_id WHERE j.approved = 1")
    params = []
    if q:
        sql += " AND (j.title LIKE ? OR j.description LIKE ?)"
        params += [f"%{q}%", f"%{q}%"]
    if category:
        sql += " AND j.category = ?"
        params.append(category)
    if min_budget:
        sql += " AND j.budget >= ?"
        params.append(float(min_budget))
    if max_budget:
        sql += " AND j.budget <= ?"
        params.append(float(max_budget))
    sql += " ORDER BY j.id"
    jobs = db.execute(sql, params).fetchall()
    return render_template("jobs.html", jobs=jobs, categories=CATEGORIES,
                           q=q, category=category,
                           min_budget=min_budget, max_budget=max_budget)


@app.route("/jobs/<int:job_id>")
def job_detail(job_id):
    db = get_db()
    job = db.execute(
        "SELECT j.*, u.name AS client_name, u.email AS client_email"
        " FROM jobs j JOIN users u ON u.id = j.client_id WHERE j.id = ?",
        (job_id,)).fetchone()
    if not job:
        abort(404)
    proposals = db.execute(
        "SELECT p.*, u.name AS freelancer_name, u.rating AS freelancer_rating"
        " FROM proposals p JOIN users u ON u.id = p.freelancer_id"
        " WHERE p.job_id = ? ORDER BY p.id", (job_id,)).fetchall()
    return render_template("job_detail.html", job=job, proposals=proposals)


@app.route("/jobs/new", methods=["GET", "POST"])
@role_required("client", "admin")
def post_job():
    if request.method == "POST":
        title = request.form["title"].strip()
        description = request.form["description"].strip()
        category = request.form["category"]
        budget = float(request.form["budget"])
        if not title or not description or budget <= 0:
            flash("Please fill in all fields with a budget above $0.")
            return render_template("post_job.html", categories=CATEGORIES)
        db = get_db()
        db.execute(
            "INSERT INTO jobs (title, description, category, budget, status, client_id, created)"
            " VALUES (?, ?, ?, ?, 'Open', ?, ?)",
            (title, description, category, budget, current_user()["id"],
             datetime.now().strftime("%Y-%m-%d %H:%M")))
        db.commit()
        flash("Job posted! It is now visible on the jobs page.")
        return redirect(url_for("job_list"))
    return render_template("post_job.html", categories=CATEGORIES)


@app.route("/jobs/<int:job_id>/propose", methods=["GET", "POST"])
@role_required("freelancer", "admin")
def propose(job_id):
    db = get_db()
    job = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if not job:
        abort(404)
    if job["status"] != "Open":
        flash("This job is no longer open for proposals.")
        return redirect(url_for("job_detail", job_id=job_id))
    if request.method == "POST":
        cover = request.form["cover_letter"].strip()
        bid = float(request.form["bid"])
        if not cover or bid <= 0:
            flash("Please write a cover letter and a bid above $0.")
            return render_template("propose.html", job=job)
        db.execute(
            "INSERT INTO proposals (job_id, freelancer_id, cover_letter, bid, created)"
            " VALUES (?, ?, ?, ?, ?)",
            (job_id, current_user()["id"], cover, bid,
             datetime.now().strftime("%Y-%m-%d %H:%M")))
        db.commit()
        flash("Proposal sent! The client will review it.")
        return redirect(url_for("job_detail", job_id=job_id))
    return render_template("propose.html", job=job)


@app.route("/proposals/<int:proposal_id>/hire", methods=["POST"])
@login_required
def hire(proposal_id):
    db = get_db()
    user = current_user()
    prop = db.execute("SELECT * FROM proposals WHERE id = ?", (proposal_id,)).fetchone()
    if not prop:
        abort(404)
    job = db.execute("SELECT * FROM jobs WHERE id = ?", (prop["job_id"],)).fetchone()
    if user["role"] != "admin" and job["client_id"] != user["id"]:
        abort(403)
    if job["status"] != "Open":
        flash("This job has already been filled.")
        return redirect(url_for("job_detail", job_id=job["id"]))
    db.execute("UPDATE proposals SET status='Accepted' WHERE id = ?", (proposal_id,))
    db.execute("UPDATE proposals SET status='Declined' WHERE job_id = ? AND id != ?",
               (job["id"], proposal_id))
    cur = db.execute(
        "INSERT INTO contracts (job_id, freelancer_id, client_id, total, status, created)"
        " VALUES (?, ?, ?, ?, 'Active', ?)",
        (job["id"], prop["freelancer_id"], job["client_id"], prop["bid"],
         datetime.now().strftime("%Y-%m-%d %H:%M")))
    contract_id = cur.lastrowid
    db.execute("UPDATE jobs SET status='In Progress' WHERE id = ?", (job["id"],))
    # Split the contract into two demo milestones: 50% now, 50% on delivery.
    half = round(prop["bid"] / 2, 2)
    db.execute("INSERT INTO milestones (contract_id, title, amount, status)"
               " VALUES (?, 'First delivery', ?, 'Funded')", (contract_id, half))
    db.execute("INSERT INTO milestones (contract_id, title, amount, status)"
               " VALUES (?, 'Final delivery', ?, 'Funded')",
               (contract_id, round(prop["bid"] - half, 2)))
    db.commit()
    flash("Freelancer hired! A contract with milestones was created. (Demo — no payment taken.)")
    return redirect(url_for("contract_detail", contract_id=contract_id))


@app.route("/contracts/<int:contract_id>")
@login_required
def contract_detail(contract_id):
    db = get_db()
    user = current_user()
    contract = db.execute(
        "SELECT c.*, j.title AS job_title, f.name AS freelancer_name, cl.name AS client_name"
        " FROM contracts c JOIN jobs j ON j.id = c.job_id"
        " JOIN users f ON f.id = c.freelancer_id"
        " JOIN users cl ON cl.id = c.client_id WHERE c.id = ?",
        (contract_id,)).fetchone()
    if not contract:
        abort(404)
    if user["role"] != "admin" and user["id"] not in (contract["freelancer_id"], contract["client_id"]):
        abort(403)
    milestones = db.execute(
        "SELECT * FROM milestones WHERE contract_id = ? ORDER BY id", (contract_id,)).fetchall()
    messages = db.execute(
        "SELECT m.*, u.name AS sender_name FROM messages m"
        " JOIN users u ON u.id = m.sender_id WHERE m.contract_id = ? ORDER BY m.id",
        (contract_id,)).fetchall()
    reviews = db.execute(
        "SELECT r.*, u.name AS reviewer_name FROM reviews r"
        " JOIN users u ON u.id = r.reviewer_id WHERE r.contract_id = ? ORDER BY r.id",
        (contract_id,)).fetchall()
    return render_template("contract.html", contract=contract, milestones=milestones,
                           messages=messages, reviews=reviews)


@app.route("/milestones/<int:milestone_id>/advance", methods=["POST"])
@login_required
def advance_milestone(milestone_id):
    db = get_db()
    ms = db.execute("SELECT * FROM milestones WHERE id = ?", (milestone_id,)).fetchone()
    if not ms:
        abort(404)
    idx = MILESTONE_STEPS.index(ms["status"])
    if idx < len(MILESTONE_STEPS) - 1:
        db.execute("UPDATE milestones SET status = ? WHERE id = ?",
                   (MILESTONE_STEPS[idx + 1], milestone_id))
        db.commit()
        flash(f"Milestone moved to {MILESTONE_STEPS[idx + 1]}. (Demo — no payment taken.)")
    return redirect(url_for("contract_detail", contract_id=ms["contract_id"]))


@app.route("/contracts/<int:contract_id>/message", methods=["POST"])
@login_required
def send_message(contract_id):
    db = get_db()
    body = request.form["body"].strip()
    if body:
        db.execute(
            "INSERT INTO messages (contract_id, sender_id, body, created) VALUES (?, ?, ?, ?)",
            (contract_id, current_user()["id"], body,
             datetime.now().strftime("%Y-%m-%d %H:%M")))
        db.commit()
        flash("Message sent.")
    return redirect(url_for("contract_detail", contract_id=contract_id))


@app.route("/contracts/<int:contract_id>/review", methods=["POST"])
@login_required
def add_review(contract_id):
    db = get_db()
    rating = int(request.form["rating"])
    comment = request.form["comment"].strip()
    contract = db.execute("SELECT * FROM contracts WHERE id = ?", (contract_id,)).fetchone()
    if not contract:
        abort(404)
    user = current_user()
    reviewee = contract["freelancer_id"] if user["id"] == contract["client_id"] else contract["client_id"]
    if 1 <= rating <= 5 and comment:
        db.execute(
            "INSERT INTO reviews (contract_id, reviewer_id, reviewee_id, rating, comment)"
            " VALUES (?, ?, ?, ?, ?)",
            (contract_id, user["id"], reviewee, rating, comment))
        db.commit()
        flash("Review saved. Thank you!")
    return redirect(url_for("contract_detail", contract_id=contract_id))


@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    user = current_user()
    my_jobs = db.execute(
        "SELECT * FROM jobs WHERE client_id = ? ORDER BY id", (user["id"],)).fetchall()
    my_proposals = db.execute(
        "SELECT p.*, j.title AS job_title FROM proposals p"
        " JOIN jobs j ON j.id = p.job_id WHERE p.freelancer_id = ? ORDER BY p.id",
        (user["id"],)).fetchall()
    my_contracts = db.execute(
        "SELECT c.*, j.title AS job_title FROM contracts c"
        " JOIN jobs j ON j.id = c.job_id"
        " WHERE c.client_id = ? OR c.freelancer_id = ? ORDER BY c.id",
        (user["id"], user["id"])).fetchall()
    return render_template("dashboard.html", my_jobs=my_jobs,
                           my_proposals=my_proposals, my_contracts=my_contracts)


@app.route("/freelancers")
def freelancer_list():
    db = get_db()
    freelancers = db.execute(
        "SELECT * FROM users WHERE role = 'freelancer' ORDER BY rating DESC").fetchall()
    return render_template("freelancers.html", freelancers=freelancers)


@app.route("/admin")
@role_required("admin")
def admin_panel():
    db = get_db()
    users = db.execute("SELECT * FROM users ORDER BY id").fetchall()
    jobs = db.execute(
        "SELECT j.*, u.name AS client_name FROM jobs j"
        " JOIN users u ON u.id = j.client_id ORDER BY j.id").fetchall()
    disputes = db.execute(
        "SELECT d.*, u.name AS raised_by_name, j.title AS job_title"
        " FROM disputes d JOIN users u ON u.id = d.raised_by"
        " JOIN contracts c ON c.id = d.contract_id"
        " JOIN jobs j ON j.id = c.job_id ORDER BY d.id").fetchall()
    contracts = db.execute(
        "SELECT c.*, j.title AS job_title FROM contracts c"
        " JOIN jobs j ON j.id = c.job_id ORDER BY c.id").fetchall()
    return render_template("admin.html", users=users, jobs=jobs,
                           disputes=disputes, contracts=contracts)


@app.route("/admin/disputes/<int:dispute_id>/resolve", methods=["POST"])
@role_required("admin")
def resolve_dispute(dispute_id):
    db = get_db()
    db.execute("UPDATE disputes SET status='Resolved' WHERE id = ?", (dispute_id,))
    db.commit()
    flash("Dispute marked as resolved.")
    return redirect(url_for("admin_panel"))


@app.route("/admin/jobs/<int:job_id>/toggle", methods=["POST"])
@role_required("admin")
def toggle_job(job_id):
    db = get_db()
    job = db.execute("SELECT approved FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if job:
        db.execute("UPDATE jobs SET approved = ? WHERE id = ?",
                   (0 if job["approved"] else 1, job_id))
        db.commit()
    return redirect(url_for("admin_panel"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and user["password"] == password:
            session["user_id"] = user["id"]
            flash(f"Welcome back, {user['name']}!")
            return redirect(url_for("dashboard"))
        flash("Wrong email or password. Try a demo login below.")
    return render_template("login.html", demo_logins=DEMO_LOGINS)


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out.")
    return redirect(url_for("index"))


if __name__ == "__main__":
    ensure_db()
    app.run(debug=True, port=5000)
