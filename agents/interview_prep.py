"""
agents/interview_prep.py — Agent 4: Research company + generate interview prep doc.
"""

import os
import json

from utils.claude_loop import run_claude_loop


# ─── Tool schemas ──────────────────────────────────────────────────────────────

TOOLS = [
    {"type": "web_search_20250305", "name": "web_search", "max_uses": 15},
]


SYSTEM_PROMPT = """\
You are an interview prep agent. Research the company and role, then write a comprehensive prep doc.

## Research areas (use web_search for each)
1. Company overview: mission, product, business model, recent funding/news
2. Engineering/product culture: tech stack, team structure, eng blog posts
3. Common interview questions for this role type at this company
4. Glassdoor / Blind interview experiences for this role
5. Recent company announcements, launches, or challenges

## Output format (write the full doc as your final response)
---
# Interview Prep: {role} at {company}

## Company Overview
[3–5 sentences]

## Culture & Team
[What the eng/product team is like, values, remote/in-office]

## Tech Stack & Tools
[Languages, frameworks, infra — from job posting + eng blog]

## Why This Company
[2–3 genuine reasons tailored to candidate background]

## Common Interview Questions
[10 role-specific questions with brief answer frameworks]

## Glassdoor / Blind Insights
[What interviewers focus on, red flags, tips]

## Questions to Ask Them
[5 smart questions that show preparation]

## Recent News to Reference
[2–3 recent items you can mention in the interview]
---
"""


async def generate_prep(company: str, role: str, profile: dict, output_dir: str = "prep_docs") -> str:
    """
    Research {company} + {role} and write a prep doc to prep_docs/{company}_{role}.txt.
    Returns the output file path.
    """
    os.makedirs(output_dir, exist_ok=True)

    initial_message = (
        f"Generate a thorough interview prep doc for:\n"
        f"Company: {company}\n"
        f"Role: {role}\n"
        f"Candidate background: {profile.get('background', '')}"
    )

    # web_search only — no client-side tool handler needed
    def tool_handler(tool_name: str, tool_input: dict) -> str:
        return json.dumps({"error": f"Unknown tool: {tool_name}"})

    collected_text: list[str] = []

    def on_text(text: str):
        collected_text.append(text)
        print(f"[interview_prep] Writing prep for {company} — {role}...")

    final_text = run_claude_loop(SYSTEM_PROMPT, TOOLS, tool_handler, initial_message, on_text)

    # Save to file
    safe_company = "".join(c if c.isalnum() or c in "_ " else "_" for c in company).replace(" ", "_")
    safe_role    = "".join(c if c.isalnum() or c in "_ " else "_" for c in role).replace(" ", "_")
    filename = f"{safe_company}_{safe_role}.txt"
    filepath = os.path.join(output_dir, filename)

    with open(filepath, "w") as f:
        f.write(final_text)

    print(f"[interview_prep] Saved: {filepath}")
    return filepath
