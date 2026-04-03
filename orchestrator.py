"""
orchestrator.py — Entry point for the multi-agent job search system.

Usage:
  python orchestrator.py                        # full pipeline
  python orchestrator.py --prep "Stripe" "SWE"  # interview prep only
"""

import asyncio
import argparse
import sys

import config
from agents.job_finder import find_and_apply
from agents.networking import run_networking
from agents.tracker import run_tracker
from agents.interview_prep import generate_prep


# ─── Build profile dict from config ───────────────────────────────────────────

def build_profile() -> dict:
    return {
        "name":             config.YOUR_NAME,
        "background":       config.YOUR_BACKGROUND,
        "roles":            config.JOB_ROLES,
        "locations":        config.JOB_LOCATIONS,
        "jobs_per_search":  config.JOBS_PER_SEARCH,
        "linkedin_email":   config.LINKEDIN_EMAIL,
        "linkedin_password": config.LINKEDIN_PASSWORD,
        "resume_path":      config.RESUME_PATH,
        "headless":         config.PLAYWRIGHT_HEADLESS,
    }


def build_tracker_config() -> dict:
    return {
        "spreadsheet_name":  config.SPREADSHEET_NAME,
        "credentials_file":  config.GMAIL_CREDENTIALS_FILE,
        "sheets_token_file": config.SHEETS_TOKEN_FILE,
        "sheets_scopes":     config.SHEETS_SCOPES,
    }


# ─── Full pipeline ─────────────────────────────────────────────────────────────

async def main():
    profile        = build_profile()
    tracker_config = build_tracker_config()

    print("\n══════════════════════════════════════════════")
    print("  Job Search System — starting")
    print("══════════════════════════════════════════════\n")

    # ── Agent 1: Find + apply ──────────────────────────────────────────────────
    print("▶ Agent 1: Finding and applying to jobs...\n")
    jobs = await find_and_apply(profile)
    print(f"\n✓ Agent 1 done — {len(jobs)} jobs processed\n")

    if not jobs:
        print("No jobs found. Check your config (roles, locations) and try again.")
        return

    # ── Agents 2 + 3 (applications) run concurrently ──────────────────────────
    print("▶ Agents 2 + 3 running concurrently...\n")
    outreach, _ = await asyncio.gather(
        run_networking(
            jobs,
            profile,
            credentials_file=config.GMAIL_CREDENTIALS_FILE,
            token_file=config.GMAIL_TOKEN_FILE,
        ),
        run_tracker(jobs, [], tracker_config),
    )
    print(f"\n✓ Agent 2 done — {len(outreach)} outreach emails sent")
    print("✓ Agent 3 done — applications logged\n")

    # ── Agent 3: update outreach columns ──────────────────────────────────────
    await run_tracker([], outreach, tracker_config)
    print("✓ Agent 3 done — outreach columns updated\n")

    # ── Summary ───────────────────────────────────────────────────────────────
    applied = [j for j in jobs if j.get("status") == "applied"]
    emails_sent = [o for o in outreach if o.get("email_sent")]

    print("══════════════════════════════════════════════")
    print(f"  Applied to  : {len(applied)} jobs")
    print(f"  Emails sent : {len(emails_sent)}")
    print(f"  Spreadsheet : {config.SPREADSHEET_NAME}")
    print("══════════════════════════════════════════════\n")

    for j in applied:
        print(f"  ✓ {j['title']} @ {j['company']}")
    for o in emails_sent:
        print(f"  ✉ {o['contact_name']} @ {o['company']} ({o['contact_email']})")


# ─── Interview prep (on-demand) ────────────────────────────────────────────────

async def prep_mode(company: str, role: str):
    profile = build_profile()
    print(f"\n▶ Generating interview prep: {role} @ {company}\n")
    filepath = await generate_prep(
        company, role, profile, output_dir=config.PREP_OUTPUT_DIR
    )
    print(f"\n✓ Prep doc saved to: {filepath}\n")


# ─── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Multi-agent job search system")
    parser.add_argument(
        "--prep",
        nargs=2,
        metavar=("COMPANY", "ROLE"),
        help='Generate interview prep: --prep "Stripe" "Senior SWE"',
    )
    args = parser.parse_args()

    if args.prep:
        asyncio.run(prep_mode(args.prep[0], args.prep[1]))
    else:
        asyncio.run(main())
