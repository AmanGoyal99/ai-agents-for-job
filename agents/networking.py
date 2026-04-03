"""
agents/networking.py — Agent 2: Find HM/recruiter and send Gmail outreach.
Reuses the approach from agent.py but fully automated (no confirmation prompt).
"""

import json
import re
import requests

from utils.claude_loop import run_claude_loop
from utils.gmail import send_email


# ─── Tool schemas ──────────────────────────────────────────────────────────────

TOOLS = [
    {"type": "web_search_20250305", "name": "web_search", "max_uses": 30},
    {
        "name": "fetch_url",
        "description": "Fetch plain text from a URL (LinkedIn profile, company page, etc.)",
        "input_schema": {
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
    },
    {
        "name": "send_email",
        "description": (
            "Send a personalised outreach email to the hiring manager or recruiter. "
            "Call this immediately after drafting — no confirmation needed."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "to":      {"type": "string"},
                "subject": {"type": "string"},
                "body":    {"type": "string"},
                "company": {"type": "string", "description": "Company name (for tracking)"},
                "contact_name": {"type": "string"},
            },
            "required": ["to", "subject", "body", "company", "contact_name"],
        },
    },
]


SYSTEM_PROMPT = """\
You are a networking agent. Goal: reach hiring managers and recruiters directly for each job.

## Workflow (per job)
1. web_search: "{company} {role} hiring manager site:linkedin.com"
2. web_search: "{company} recruiter {department} site:linkedin.com"
3. web_search: "{first} {last} {company} email" — try common patterns
4. fetch_url if needed to confirm name/email
5. Draft a personalised outreach email (see rules)
6. Call send_email immediately — do NOT ask for confirmation

## Email rules
- Under 150 words, no fluff
- Subject: "Quick question about the {role} role"
- Open with first name only
- 2–3 sentence body: what you do → why this role/company → ask for 15-min call
- Reference ONE specific detail from the company or role
- NEVER use: passionate, results-driven, leverage, synergy, hard worker

## After processing all jobs, output CONTACTS:
CONTACTS: [{"company": "...", "contact_name": "...", "contact_email": "...", "email_sent": true|false}]
"""


def _fetch_url(url: str) -> str:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
    }
    try:
        r = requests.get(url, headers=headers, timeout=15)
        r.raise_for_status()
        text = re.sub(r"<[^>]+>", " ", r.text)
        text = re.sub(r"\s+", " ", text).strip()
        return json.dumps({"content": text[:6000]})
    except Exception as e:
        return json.dumps({"error": str(e)})


async def run_networking(
    jobs: list[dict],
    profile: dict,
    credentials_file: str = "gmail_credentials.json",
    token_file: str = "token.pickle",
) -> list[dict]:
    """
    For each applied job, find HM/recruiter and send outreach.

    jobs: list of {title, company, url, status}
    profile: {name, background, ...}
    Returns list of {company, contact_name, contact_email, email_sent}.
    """
    applied_jobs = [j for j in jobs if j.get("status") == "applied"]
    if not applied_jobs:
        print("[networking] No applied jobs to network for.")
        return []

    jobs_summary = "\n".join(
        f"- {j['title']} at {j['company']} ({j['url']})" for j in applied_jobs
    )

    initial_message = (
        f"Find and email hiring managers/recruiters for these jobs.\n\n"
        f"Candidate: {profile['name']}\n"
        f"Background: {profile['background']}\n\n"
        f"Jobs to network for:\n{jobs_summary}"
    )

    outreach_log: list[dict] = []

    def tool_handler(tool_name: str, tool_input: dict) -> str:
        if tool_name == "fetch_url":
            return _fetch_url(tool_input["url"])

        if tool_name == "send_email":
            result = send_email(
                to=tool_input["to"],
                subject=tool_input["subject"],
                body=tool_input["body"],
                credentials_file=credentials_file,
                token_file=token_file,
            )
            sent = result.get("status") == "sent"
            outreach_log.append({
                "company":       tool_input.get("company", ""),
                "contact_name":  tool_input.get("contact_name", ""),
                "contact_email": tool_input["to"],
                "email_sent":    sent,
            })
            print(f"[networking] Email to {tool_input['to']} — {'sent' if sent else 'failed'}")
            return json.dumps(result)

        return json.dumps({"error": f"Unknown tool: {tool_name}"})

    def on_text(text: str):
        print(f"[networking] {text[:200]}")

    final_text = run_claude_loop(SYSTEM_PROMPT, TOOLS, tool_handler, initial_message, on_text)

    # Parse CONTACTS from final response if present
    match = re.search(r"CONTACTS:\s*(\[.*?\])", final_text, re.DOTALL)
    if match:
        try:
            parsed = json.loads(match.group(1))
            # Merge with outreach_log (tool calls are ground truth for email_sent)
            sent_companies = {e["company"] for e in outreach_log if e["email_sent"]}
            for c in parsed:
                if c["company"] not in sent_companies:
                    c["email_sent"] = False
            return parsed
        except json.JSONDecodeError:
            pass

    return outreach_log
