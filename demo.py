"""
demo.py — End-to-end sample run of the multi-agent system.

Uses real Claude API + web_search. Mocks:
  - Playwright (prints "Would apply" instead of clicking)
  - Gmail     (prints email instead of sending)
  - gspread   (prints rows instead of writing to Sheets)

Run:  python3 demo.py
"""

import asyncio
import json
import os
import re
import requests
import anthropic

ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]

# ── Demo config (tiny scope: 1 role, 1 location, 2 jobs max) ──────────────────
DEMO_PROFILE = {
    "name":       "Alex Rivera",
    "background": "4 years backend engineering (Python/Go), built event-driven systems at a Series B fintech, looking for Senior SWE roles at growth-stage companies.",
    "roles":      ["Senior Software Engineer"],
    "locations":  ["San Francisco, CA"],
    "jobs_per_search": 2,
    "linkedin_email":   "demo@example.com",
    "linkedin_password": "demo_password",
    "resume_path": "",
    "headless": True,
}


# ── Shared: fetch URL (real HTTP) ─────────────────────────────────────────────
def fetch_url(url: str) -> str:
    headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
    try:
        r = requests.get(url, headers=headers, timeout=15)
        r.raise_for_status()
        text = re.sub(r"<[^>]+>", " ", r.text)
        text = re.sub(r"\s+", " ", text).strip()
        return json.dumps({"content": text[:4000]})
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Shared: Claude agentic loop ───────────────────────────────────────────────
def run_loop(system, tools, handler, initial_message, label):
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    messages = [{"role": "user", "content": initial_message}]
    final_text = ""

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            system=system,
            tools=tools,
            messages=messages,
        )

        for block in response.content:
            if hasattr(block, "text") and block.text:
                final_text = block.text
                # Print a short preview
                preview = block.text[:300].replace("\n", " ")
                print(f"  [{label}] {preview}{'…' if len(block.text) > 300 else ''}")

        if response.stop_reason == "end_turn":
            break

        if response.stop_reason == "tool_use":
            results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                if block.name == "web_search":
                    continue
                result_str = handler(block.name, block.input)
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result_str,
                })

            messages.append({"role": "assistant", "content": response.content})
            if results:
                messages.append({"role": "user", "content": results})

    return final_text


# ══════════════════════════════════════════════════════════════════════════════
# AGENT 1 — Job Finder (mock apply)
# ══════════════════════════════════════════════════════════════════════════════

FINDER_TOOLS = [
    {"type": "web_search_20250305", "name": "web_search", "max_uses": 10},
    {
        "name": "fetch_url",
        "description": "Fetch plain text from a URL",
        "input_schema": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]},
    },
    {
        "name": "apply_to_job",
        "description": "Apply to a job via Playwright Easy Apply",
        "input_schema": {
            "type": "object",
            "properties": {
                "url":     {"type": "string"},
                "title":   {"type": "string"},
                "company": {"type": "string"},
            },
            "required": ["url", "title", "company"],
        },
    },
]

FINDER_SYSTEM = """\
You are a job finder agent. Find matching Senior Software Engineer jobs on LinkedIn in San Francisco,
then call apply_to_job for each good match.

Steps:
1. web_search: "Senior Software Engineer" "San Francisco" jobs site:linkedin.com/jobs
2. Extract up to 2 job URLs from results
3. fetch_url each to read the job description
4. Call apply_to_job for jobs matching the candidate profile
5. Output RESULTS: [{"title": "...", "company": "...", "url": "...", "status": "applied|skipped"}]
"""

applied_jobs: list[dict] = []

def finder_handler(tool_name, tool_input):
    if tool_name == "fetch_url":
        print(f"    [fetch_url] {tool_input['url'][:80]}…")
        return fetch_url(tool_input["url"])
    if tool_name == "apply_to_job":
        title   = tool_input.get("title", "Unknown Role")
        company = tool_input.get("company", "Unknown Co")
        url     = tool_input["url"]
        print(f"    [MOCK apply] Would open Playwright → Easy Apply for: {title} @ {company}")
        result = {"status": "applied", "message": f"[DEMO] Applied to {title} at {company}"}
        applied_jobs.append({"title": title, "company": company, "url": url, "status": "applied"})
        return json.dumps(result)
    return json.dumps({"error": f"unknown tool {tool_name}"})


# ══════════════════════════════════════════════════════════════════════════════
# AGENT 2 — Networking (mock send)
# ══════════════════════════════════════════════════════════════════════════════

NETWORK_TOOLS = [
    {"type": "web_search_20250305", "name": "web_search", "max_uses": 15},
    {
        "name": "fetch_url",
        "description": "Fetch plain text from a URL",
        "input_schema": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]},
    },
    {
        "name": "send_email",
        "description": "Send outreach email. Call immediately after drafting.",
        "input_schema": {
            "type": "object",
            "properties": {
                "to":           {"type": "string"},
                "subject":      {"type": "string"},
                "body":         {"type": "string"},
                "company":      {"type": "string"},
                "contact_name": {"type": "string"},
            },
            "required": ["to", "subject", "body", "company", "contact_name"],
        },
    },
]

NETWORK_SYSTEM = """\
You are a networking agent. For each job, find the hiring manager or recruiter and send a cold outreach email.

Steps per job:
1. web_search: "{company} {role} hiring manager site:linkedin.com"
2. web_search: "{first} {last} {company} email"
3. Draft short outreach email (under 120 words, no fluff)
4. Call send_email immediately

Email rules:
- Subject: "Quick question about the {role} role"
- First name only opener
- 2–3 sentences: who you are → why them → ask for 15 min
- NEVER: passionate, results-driven, leverage, synergy

Output CONTACTS: [{"company": "...", "contact_name": "...", "contact_email": "...", "email_sent": true}]
"""

outreach_log: list[dict] = []

def network_handler(tool_name, tool_input):
    if tool_name == "fetch_url":
        print(f"    [fetch_url] {tool_input['url'][:80]}…")
        return fetch_url(tool_input["url"])
    if tool_name == "send_email":
        print(f"\n    [MOCK email] ─────────────────────────────────")
        print(f"    To      : {tool_input['to']}")
        print(f"    Subject : {tool_input['subject']}")
        print(f"    Body    :\n")
        for line in tool_input['body'].strip().split("\n"):
            print(f"      {line}")
        print(f"    ──────────────────────────────────────────────\n")
        outreach_log.append({
            "company":       tool_input.get("company", ""),
            "contact_name":  tool_input.get("contact_name", ""),
            "contact_email": tool_input["to"],
            "email_sent":    True,
        })
        return json.dumps({"status": "sent", "message_id": "demo-msg-001"})
    return json.dumps({"error": f"unknown tool {tool_name}"})


# ══════════════════════════════════════════════════════════════════════════════
# AGENT 3 — Tracker (mock Sheets)
# ══════════════════════════════════════════════════════════════════════════════

def run_tracker_mock(jobs, outreach):
    print("\n  [MOCK Sheets] ─────────────── Job Search Tracker ───────────────────")
    header = f"{'Company':<20} {'Role':<30} {'Status':<10} {'Contact':<25} {'Outreach'}"
    print(f"  {header}")
    print(f"  {'─'*95}")

    outreach_by_company = {o["company"]: o for o in outreach}

    for j in jobs:
        contact = outreach_by_company.get(j["company"], {})
        contact_str  = contact.get("contact_email", "—")
        outreach_str = "Sent" if contact.get("email_sent") else "—"
        print(f"  {j['company']:<20} {j['title']:<30} {j['status']:<10} {contact_str:<25} {outreach_str}")

    print(f"  {'─'*95}\n")


# ══════════════════════════════════════════════════════════════════════════════
# MAIN — run all agents
# ══════════════════════════════════════════════════════════════════════════════

async def main():
    p = DEMO_PROFILE
    print("\n══════════════════════════════════════════════════════════")
    print("  Multi-Agent Job Search — DEMO (mocked apply + email)")
    print("══════════════════════════════════════════════════════════\n")

    # ── Agent 1 ───────────────────────────────────────────────────────────────
    print("▶  Agent 1: Job Finder\n")
    msg = (
        f"Find and apply to Senior Software Engineer jobs in San Francisco for:\n"
        f"Name: {p['name']}\nBackground: {p['background']}"
    )
    final = run_loop(FINDER_SYSTEM, FINDER_TOOLS, finder_handler, msg, "job_finder")

    # Parse RESULTS if Claude emitted them
    match = re.search(r"RESULTS:\s*(\[.*?\])", final, re.DOTALL)
    jobs = applied_jobs  # always trust tool-call log first
    if not jobs and match:
        try:
            jobs = json.loads(match.group(1))
        except Exception:
            pass

    print(f"\n  → {len(jobs)} job(s) processed\n")

    # ── Agent 2 ───────────────────────────────────────────────────────────────
    if jobs:
        print("▶  Agent 2: Networking\n")
        jobs_summary = "\n".join(f"- {j['title']} at {j['company']} ({j['url']})" for j in jobs if j.get("status") == "applied")
        net_msg = (
            f"Find HM/recruiter and send outreach for:\n{jobs_summary}\n\n"
            f"Candidate: {p['name']}\nBackground: {p['background']}"
        )
        run_loop(NETWORK_SYSTEM, NETWORK_TOOLS, network_handler, net_msg, "networking")
        print(f"\n  → {len(outreach_log)} outreach email(s) sent\n")
    else:
        print("  (skipping Agent 2 — no applied jobs)\n")

    # ── Agent 3 ───────────────────────────────────────────────────────────────
    print("▶  Agent 3: Tracker\n")
    run_tracker_mock(jobs, outreach_log)

    # ── Summary ───────────────────────────────────────────────────────────────
    print("══════════════════════════════════════════════════════════")
    print(f"  Applied   : {len([j for j in jobs if j.get('status') == 'applied'])} job(s)")
    print(f"  Emailed   : {len(outreach_log)} contact(s)")
    print(f"  (In production: Playwright applies + Gmail sends + Sheets logs)")
    print("══════════════════════════════════════════════════════════\n")


if __name__ == "__main__":
    asyncio.run(main())
