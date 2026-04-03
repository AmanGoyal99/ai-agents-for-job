"""
config.py — Edit this file once before running.
"""

# ─── Your profile ──────────────────────────────────────────────────────────────
YOUR_NAME = "Your Name"

YOUR_BACKGROUND = (
    "e.g. 5 years of software engineering, "
    "built ML pipelines at a Series B startup, "
    "looking for Senior/Staff SWE roles at growth-stage or FAANG companies."
)

# Roles and locations to search for
JOB_ROLES = [
    "Senior Software Engineer",
    "Staff Software Engineer",
]

JOB_LOCATIONS = [
    "San Francisco, CA",
    "New York, NY",
    "Remote",
]

# Max jobs to process per (role, location) combo
JOBS_PER_SEARCH = 5

# ─── LinkedIn credentials (for Playwright Easy Apply) ──────────────────────────
LINKEDIN_EMAIL = "your@email.com"
LINKEDIN_PASSWORD = "your_password"

# Path to your resume PDF (optional — leave as "" to skip resume upload)
RESUME_PATH = ""  # e.g. "/Users/you/resume.pdf"

# ─── Playwright ────────────────────────────────────────────────────────────────
# False = browser window visible (recommended so you can handle CAPTCHAs)
PLAYWRIGHT_HEADLESS = False

# ─── Google Sheets tracking ────────────────────────────────────────────────────
SPREADSHEET_NAME = "Job Search Tracker"

# ─── Interview prep output directory ──────────────────────────────────────────
PREP_OUTPUT_DIR = "prep_docs"

# ─── Credential file paths ────────────────────────────────────────────────────
GMAIL_CREDENTIALS_FILE = "gmail_credentials.json"
GMAIL_TOKEN_FILE = "token.pickle"
SHEETS_TOKEN_FILE = "sheets_token.pickle"

# OAuth scopes — expanded to include Sheets + Drive
GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.send"]
SHEETS_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]
