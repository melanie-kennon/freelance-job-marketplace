# WorkBridge — Freelance Job Marketplace (DEMO)

An Upwork-style freelance job marketplace built with **Flask + Python + SQLite**.
Clients post jobs, freelancers send proposals, clients hire, and work moves
through milestones with messaging and reviews. An admin panel handles job
approvals and disputes.

## DEMO notice

This is a **demonstration project only**:

- All people, jobs, proposals, reviews, messages and disputes are **fictional
  sample data**. No real clients, freelancers or businesses are involved.
- There are **no real payments**. Every payment-related button says
  **"Demo — no payment taken"** and no card details are ever asked for.
- Passwords are plain demo passwords stored in the sample database. Do not
  use real credentials here.

## Demo logins

| Role       | Email                   | Password       |
|------------|-------------------------|----------------|
| Client     | client@work.com         | client123      |
| Freelancer | freelancer@work.com     | freelancer123  |
| Admin      | admin@work.com          | admin123       |

## How to run

```bash
pip install -r requirements.txt
python3 app.py
```

Then open **http://127.0.0.1:5000** in your browser.

The SQLite database (`workbridge.db`) is created automatically on first run
with the sample data below. Delete `workbridge.db` and restart the app to
reset the demo back to its original sample data.

## How to run the tests

```bash
python3 test_app.py
```

(Uses Python's built-in `unittest` and Flask's test client; no extra
test packages needed.)

## Sample-data totals (all fictional)

| Item | Count / Amount |
|------|----------------|
| Jobs posted | 8 (3 Open, 3 In Progress, 2 Completed) |
| Proposals | 12 |
| Freelancers | 6 |
| Clients | 4 |
| Contracts (milestone jobs) | 5 |
| Reviews | 3 |
| Disputes | 2 |
| **Total demo contract value** | **$13,150** |

Contract values, which add up to the total:

| Contract (job) | Freelancer | Total |
|----------------|------------|-------|
| Build a Small Business Website | Felix Freelancer | $3,200 |
| Python Data Tracker with SQLite | Marcus Webb | $2,800 |
| Excel Sales Dashboard | Marcus Webb | $2,500 |
| Help Desk Ticket System | Tara Nguyen | $1,900 |
| Mobile App UI Mockups | Jordan Lee | $2,750 |
| **Total** | | **$13,150** |

Every contract's milestones add up to its contract total — for example,
the website contract is $1,200 + $1,000 + $1,000 = $3,200.

## What each page does

| Page | What it does |
|------|--------------|
| `/` (Home) | Intro, demo stats (jobs, freelancers, contracts, contract value), open jobs, how it works. |
| `/jobs` (Browse Jobs) | Search by keyword, filter by category and budget range (min/max). |
| `/jobs/<id>` (Job detail) | Full job description, budget, and its proposals. Clients/admins see proposals and can hire; freelancers see a "Send a Proposal" button. |
| `/jobs/new` (Post a Job) | Client/admin form: title, description, category, budget. |
| `/jobs/<id>/propose` | Freelancer form: bid amount and cover letter. |
| `/dashboard` | Your jobs (clients), your proposals (freelancers), and your contracts. |
| `/contracts/<id>` | Milestone tracker (Funded → In Progress → Submitted → Approved → Paid), message thread between client and freelancer, and star reviews. Buttons to advance a milestone, send a message, and leave a review. |
| `/freelancers` | Freelancer profiles with skills, star ratings and (fictional) contact details. |
| `/admin` | Admin panel: all users, all jobs (approve/hide a listing), all contracts, and disputes with a "Mark Resolved" action. |
| `/login` / `/logout` | Log in with a demo account (table above) or log out. |

## Milestone flow

Work moves through: **Funded → In Progress → Submitted → Approved → Paid**.
Each milestone can be advanced with a button on the contract page. This is a
demo flow only — no money moves at any step.

## Tech

- Flask 3, Python 3, SQLite (standard library `sqlite3`)
- Jinja templates with Bootstrap 5 via CDN
- No JavaScript framework, no external APIs, no payment provider
