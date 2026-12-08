"""Tests for WorkBridge — run with: python3 test_app.py"""
import os
import sqlite3
import tempfile
import unittest

import app as workbridge


class WorkBridgeTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        workbridge.DB_PATH = os.path.join(self.tmp.name, "test.db")
        workbridge.init_db()
        workbridge.app.config["TESTING"] = True
        self.client = workbridge.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def login(self, email, password):
        return self.client.post("/login", data={
            "email": email, "password": password}, follow_redirects=True)

    def db(self):
        conn = sqlite3.connect(workbridge.DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

    # --- pages ------------------------------------------------------
    def test_home_loads(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"WorkBridge", r.data)
        self.assertIn(b"Open Jobs", r.data)

    def test_jobs_list_loads(self):
        r = self.client.get("/jobs")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Build a Small Business Website", r.data)

    def test_jobs_filter_by_category(self):
        r = self.client.get("/jobs?category=Design")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Logo and Brand Kit Design", r.data)
        self.assertNotIn(b"Build a Small Business Website", r.data)

    def test_jobs_filter_by_budget(self):
        r = self.client.get("/jobs?min_budget=2000&max_budget=3000")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Python Data Tracker", r.data)
        self.assertNotIn(b"Blog Articles", r.data)

    def test_jobs_search(self):
        r = self.client.get("/jobs?q=Excel")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Excel Sales Dashboard", r.data)
        self.assertNotIn(b"Logo and Brand Kit Design", r.data)

    def test_job_detail_loads(self):
        r = self.client.get("/jobs/1")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Build a Small Business Website", r.data)

    def test_job_detail_404(self):
        self.assertEqual(self.client.get("/jobs/999").status_code, 404)

    def test_freelancers_page(self):
        r = self.client.get("/freelancers")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Priya Patel", r.data)

    # --- auth -------------------------------------------------------
    def test_login_client(self):
        r = self.login("client@work.com", "client123")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Dana Client", r.data)

    def test_login_freelancer(self):
        r = self.login("freelancer@work.com", "freelancer123")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Felix Freelancer", r.data)

    def test_login_admin(self):
        r = self.login("admin@work.com", "admin123")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Amy Admin", r.data)

    def test_login_wrong_password(self):
        r = self.login("client@work.com", "wrong")
        self.assertIn(b"Wrong email or password", r.data)

    def test_dashboard_requires_login(self):
        r = self.client.get("/dashboard", follow_redirects=True)
        self.assertIn(b"Log in", r.data)

    # --- posting, proposing, hiring --------------------------------
    def test_post_job_as_client(self):
        self.login("client@work.com", "client123")
        r = self.client.post("/jobs/new", data={
            "title": "Test Job Posting", "description": "A test job.",
            "category": "Writing", "budget": "400"}, follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Test Job Posting", r.data)

    def test_post_job_forbidden_for_freelancer(self):
        self.login("freelancer@work.com", "freelancer123")
        self.assertEqual(self.client.get("/jobs/new").status_code, 403)

    def test_send_proposal_as_freelancer(self):
        self.login("freelancer@work.com", "freelancer123")
        r = self.client.post("/jobs/3/propose", data={
            "cover_letter": "I can do this brand kit.",
            "bid": "1450"}, follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Proposal sent", r.data)

    def test_hire_creates_contract_and_milestones(self):
        # Job 3 (Logo, open, owned by client 1) + proposal 5 (bid $1,400)
        self.login("client@work.com", "client123")
        r = self.client.post("/proposals/5/hire", follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Freelancer hired", r.data)
        conn = self.db()
        contract = conn.execute(
            "SELECT * FROM contracts WHERE job_id = 3").fetchone()
        self.assertIsNotNone(contract)
        self.assertEqual(contract["total"], 1400)
        ms_total = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) t FROM milestones WHERE contract_id = ?",
            (contract["id"],)).fetchone()["t"]
        self.assertEqual(ms_total, 1400)
        job = conn.execute("SELECT status FROM jobs WHERE id = 3").fetchone()
        self.assertEqual(job["status"], "In Progress")
        conn.close()

    # --- milestones, messages, reviews ------------------------------
    def test_milestone_advance(self):
        self.login("client@work.com", "client123")
        # Milestone 3 starts "In Progress"
        r = self.client.post("/milestones/3/advance", follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Submitted", r.data)

    def test_send_message(self):
        self.login("client@work.com", "client123")
        r = self.client.post("/contracts/1/message",
                             data={"body": "Hello from the test."},
                             follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Hello from the test.", r.data)

    def test_add_review(self):
        self.login("client@work.com", "client123")
        r = self.client.post("/contracts/1/review",
                             data={"rating": "5", "comment": "Excellent work!"},
                             follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Excellent work!", r.data)

    # --- admin ------------------------------------------------------
    def test_admin_forbidden_for_client(self):
        self.login("client@work.com", "client123")
        self.assertEqual(self.client.get("/admin").status_code, 403)

    def test_admin_panel_loads(self):
        self.login("admin@work.com", "admin123")
        r = self.client.get("/admin")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Admin Panel", r.data)
        self.assertIn(b"Disputes", r.data)

    def test_admin_resolves_dispute(self):
        self.login("admin@work.com", "admin123")
        r = self.client.post("/admin/disputes/1/resolve", follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        conn = self.db()
        status = conn.execute(
            "SELECT status FROM disputes WHERE id = 1").fetchone()["status"]
        self.assertEqual(status, "Resolved")
        conn.close()

    # --- sample-data totals -----------------------------------------
    def test_sample_data_totals(self):
        conn = self.db()
        counts = {
            "jobs": conn.execute("SELECT COUNT(*) c FROM jobs").fetchone()["c"],
            "proposals": conn.execute("SELECT COUNT(*) c FROM proposals").fetchone()["c"],
            "freelancers": conn.execute(
                "SELECT COUNT(*) c FROM users WHERE role='freelancer'").fetchone()["c"],
            "clients": conn.execute(
                "SELECT COUNT(*) c FROM users WHERE role='client'").fetchone()["c"],
            "contracts": conn.execute("SELECT COUNT(*) c FROM contracts").fetchone()["c"],
        }
        self.assertEqual(counts, {"jobs": 8, "proposals": 12,
                                  "freelancers": 6, "clients": 4, "contracts": 5})
        total = conn.execute("SELECT SUM(total) t FROM contracts").fetchone()["t"]
        self.assertEqual(total, 13150)
        # Every contract's milestones must add up to its total.
        for row in conn.execute("SELECT id, total FROM contracts").fetchall():
            ms = conn.execute(
                "SELECT SUM(amount) t FROM milestones WHERE contract_id = ?",
                (row["id"],)).fetchone()["t"]
            self.assertEqual(ms, row["total"],
                             f"milestones for contract {row['id']} do not add up")
        conn.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
