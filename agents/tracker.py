"""
agents/tracker.py — Agent 3: Log applications and outreach to Google Sheets.
No Claude needed — pure gspread API calls.
"""

import datetime
import gspread
from google.oauth2.credentials import Credentials

from utils.gmail import get_credentials


SHEET_COLUMNS = [
    "Company", "Role", "URL", "Applied Date",
    "Status", "Contact Name", "Contact Email",
    "Outreach Sent", "Reply", "Interview Scheduled",
]


def get_sheet(config: dict):
    """
    Open (or create) the tracker spreadsheet and return the first worksheet.
    Uses the same gmail_credentials.json expanded with Sheets + Drive scopes.
    """
    creds = get_credentials(
        credentials_file=config.get("credentials_file", "gmail_credentials.json"),
        token_file=config.get("sheets_token_file", "sheets_token.pickle"),
        scopes=config.get("sheets_scopes", [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]),
    )

    gc = gspread.authorize(creds)
    spreadsheet_name = config.get("spreadsheet_name", "Job Search Tracker")

    try:
        sh = gc.open(spreadsheet_name)
    except gspread.SpreadsheetNotFound:
        sh = gc.create(spreadsheet_name)
        print(f"[tracker] Created new spreadsheet: {spreadsheet_name}")

    ws = sh.sheet1
    # Write header row if sheet is empty
    if ws.row_count == 0 or not ws.row_values(1):
        ws.append_row(SHEET_COLUMNS)
        print("[tracker] Header row written.")

    return ws


def _find_row(ws, company: str, role: str) -> int | None:
    """Return 1-based row index if company+role already exists, else None."""
    records = ws.get_all_values()
    for i, row in enumerate(records[1:], start=2):  # skip header
        if len(row) >= 2 and row[0] == company and row[1] == role:
            return i
    return None


def log_application(ws, job: dict):
    """
    Append or update a row for a job application.
    job: {title, company, url, status}
    """
    company = job.get("company", "")
    role    = job.get("title", "")
    row_idx = _find_row(ws, company, role)

    today = datetime.date.today().isoformat()
    row_data = [
        company,
        role,
        job.get("url", ""),
        today,
        job.get("status", "applied"),
        "", "", "", "", "",  # contact + outreach columns filled later
    ]

    if row_idx:
        ws.update(f"A{row_idx}:J{row_idx}", [row_data])
    else:
        ws.append_row(row_data)

    print(f"[tracker] Logged application: {role} @ {company}")


def log_outreach(ws, company: str, contact: dict):
    """
    Update outreach columns for an existing company row.
    contact: {contact_name, contact_email, email_sent}
    """
    records = ws.get_all_values()
    for i, row in enumerate(records[1:], start=2):
        if row and row[0] == company:
            ws.update(f"F{i}:H{i}", [[
                contact.get("contact_name", ""),
                contact.get("contact_email", ""),
                "Yes" if contact.get("email_sent") else "No",
            ]])
            print(f"[tracker] Updated outreach for {company}")
            return

    print(f"[tracker] Warning: no row found for {company} to update outreach")


async def run_tracker(jobs: list, outreach: list, config: dict):
    """
    Log all applications and outreach contacts to the spreadsheet.
    Safe to call twice: first with jobs (outreach=[]), then with outreach (jobs=[]).
    """
    ws = get_sheet(config)

    for job in jobs:
        log_application(ws, job)

    for contact in outreach:
        log_outreach(ws, contact.get("company", ""), contact)

    print(f"[tracker] Done — {len(jobs)} applications, {len(outreach)} outreach rows updated.")
