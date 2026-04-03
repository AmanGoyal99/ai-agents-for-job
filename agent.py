"""
Job Search Agent — simplified
Requires only: ANTHROPIC_API_KEY + gmail_credentials.json

Web search is handled by Claude natively (no Tavily/Proxycurl/Hunter needed).
"""

import os
import json
import pickle
import base64
import re
import requests
import anthropic
from email.mime.text import MIMEText
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build


ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


# ─────────────────────────────────────────────
# TOOL IMPLEMENTATIONS (no external API keys)
# ─────────────────────────────────────────────

def fetch_url(url: str) -> dict:
    """Scrape a job posting URL — plain HTTP, no API key."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
    }
    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        # Strip HTML tags without needing BeautifulSoup
        text = re.sub(r"<[^>]+>", " ", response.text)
        text = re.sub(r"\s+", " ", text).strip()
        return {"content": text[:6000]}
    except Exception as e:
        return {"error": str(e)}


def get_gmail_service():
    """Authenticate and return a Gmail API service (saves token after first run)."""
    creds = None
    if os.path.exists("token.pickle"):
        with open("token.pickle", "rb") as f:
            creds = pickle.load(f)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "gmail_credentials.json", GMAIL_SCOPES
            )
            creds = flow.run_local_server(port=0)
        with open("token.pickle", "wb") as f:
            pickle.dump(creds, f)

    return build("gmail", "v1", credentials=creds)


def send_email(to: str, subject: str, body: str) -> dict:
    """Send email from your Gmail account."""
    service = get_gmail_service()
    message = MIMEText(body)
    message["to"] = to
    message["subject"] = subject
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    result = service.users().messages().send(userId="me", body={"raw": raw}).execute()
    return {"status": "sent", "message_id": result["id"]}


# ─────────────────────────────────────────────
# TOOL ROUTER
# ─────────────────────────────────────────────

def process_tool_call(tool_name: str, tool_input: dict) -> str:
    if tool_name == "fetch_url":
        return json.dumps(fetch_url(tool_input["url"]))
    if tool_name == "send_email":
        return json.dumps(send_email(tool_input["to"], tool_input["subject"], tool_input["body"]))
    return json.dumps({"error": f"Unknown tool: {tool_name}"})


# ─────────────────────────────────────────────
# TOOL SCHEMAS
# ─────────────────────────────────────────────

TOOLS = [
    # Claude's built-in web search — handled server-side by Anthropic, no API key needed
    {
        "type": "web_search_20250305",
        "name": "web_search",
        "max_uses": 10,
    },
    # Plain HTTP fetch — no API key needed
    {
        "name": "fetch_url",
        "description": (
            "Fetch raw text content from a URL "
            "(job posting, company about page, LinkedIn profile, etc.)"
        ),
        "input_schema": {
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
    },
    # Gmail sender — uses local OAuth credentials, no API key
    {
        "name": "send_email",
        "description": "Send an outreach email via Gmail. ONLY call after user confirms.",
        "input_schema": {
            "type": "object",
            "properties": {
                "to":      {"type": "string"},
                "subject": {"type": "string"},
                "body":    {"type": "string"},
            },
            "required": ["to", "subject", "body"],
        },
    },
]


# ─────────────────────────────────────────────
# SYSTEM PROMPT
# ─────────────────────────────────────────────

SYSTEM_PROMPT = """You are a job search agent. Goal: reach the hiring manager (HM) and recruiter directly — bypassing the ATS.

## Workflow

1. **Fetch the job posting** with fetch_url → extract company name, role title, team, requirements
2. **Find the hiring manager** with web_search:
   - "[company] [role] hiring manager site:linkedin.com"
   - "[company] engineering manager linkedin" (or relevant department)
3. **Find the recruiter** with web_search:
   - "[company] recruiter [department] site:linkedin.com"
4. **Find their email** with web_search:
   - "[first] [last] [company] email"
   - "[company] email format" → site:hunter.io or rocketreach
   - Try common patterns: firstname@company.com, f.lastname@company.com
5. **Draft outreach email** — see rules below
6. **Show the user** the full draft before sending
7. **Send only after user types "yes"**

## Email rules
- Under 150 words, no fluff
- Reference ONE specific detail from the job or company
- Subject: conversational — "Quick question about the [team] role"
- Open with first name, skip pleasantries
- 2–3 sentence body: what you do → why this role → specific ask
- End with: ask for 15-min call on a specific day
- NEVER use: passionate, results-driven, leverage, synergy, hard worker

## Before sending, always show:
Recipient: [name], [title], [email]
Subject: [line]
Body: [full email text]
→ "Should I send this? (yes/no)"
"""


# ─────────────────────────────────────────────
# MAIN AGENT LOOP
# ─────────────────────────────────────────────

def run_agent(job_url: str, your_name: str, your_background: str):
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    messages = [
        {
            "role": "user",
            "content": (
                f"Find the hiring manager and recruiter for this job posting, "
                f"draft a personalized outreach email, show it to me, then send after I confirm.\n\n"
                f"Job URL: {job_url}\n\n"
                f"My name: {your_name}\n"
                f"About me: {your_background}"
            ),
        }
    ]

    print(f"\nAgent starting for: {job_url}\n{'─' * 60}\n")

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        # Print any text output from the agent
        for block in response.content:
            if hasattr(block, "text") and block.text:
                print(f"Agent: {block.text}\n")

        if response.stop_reason == "end_turn":
            print("Done.")
            break

        if response.stop_reason == "tool_use":
            tool_results = []

            for block in response.content:
                if block.type != "tool_use":
                    continue

                # web_search is handled server-side by Anthropic — no action needed from us
                if block.name == "web_search":
                    continue

                tool_name  = block.name
                tool_input = block.input

                # Require explicit confirmation before sending
                if tool_name == "send_email":
                    print(f"\nRecipient : {tool_input.get('to')}")
                    print(f"Subject   : {tool_input.get('subject')}")
                    print(f"\n{tool_input.get('body')}\n")
                    confirm = input("Send this email? (yes/no): ").strip().lower()
                    if confirm != "yes":
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps({"status": "cancelled", "reason": "User declined"}),
                        })
                        continue
                else:
                    print(f"Using: {tool_name}...")

                result = process_tool_call(tool_name, tool_input)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result,
                })

            messages.append({"role": "assistant", "content": response.content})
            if tool_results:
                messages.append({"role": "user", "content": tool_results})


# ─────────────────────────────────────────────
# ENTRY POINT — edit these three lines and run
# ─────────────────────────────────────────────

if __name__ == "__main__":
    JOB_URL = "PASTE_JOB_URL_HERE"

    YOUR_NAME = "Your Name"

    YOUR_BACKGROUND = (
        "e.g. 3 years of software engineering, "
        "built data pipelines at a Series A startup, "
        "looking for Senior SWE roles at growth-stage companies."
    )

    run_agent(JOB_URL, YOUR_NAME, YOUR_BACKGROUND)
