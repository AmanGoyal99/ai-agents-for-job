"""
agents/job_finder.py — Agent 1: Find jobs via web search + apply via Playwright.
"""

import json
import re
import asyncio
import requests
from playwright.async_api import async_playwright

from utils.claude_loop import run_claude_loop


# ─── Tool schemas ──────────────────────────────────────────────────────────────

TOOLS = [
    {"type": "web_search_20250305", "name": "web_search", "max_uses": 20},
    {
        "name": "fetch_url",
        "description": "Fetch plain text from a URL (job posting, LinkedIn, etc.)",
        "input_schema": {
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
    },
    {
        "name": "apply_to_job",
        "description": (
            "Open a LinkedIn job URL and attempt Easy Apply via Playwright. "
            "Returns {status: 'applied'|'no_easy_apply'|'failed', message}."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "url":     {"type": "string", "description": "LinkedIn job URL"},
                "title":   {"type": "string", "description": "Job title"},
                "company": {"type": "string", "description": "Company name"},
            },
            "required": ["url", "title", "company"],
        },
    },
]


SYSTEM_PROMPT = """\
You are a job finder agent. Your goal: find matching job postings on LinkedIn and apply to them.

## Workflow
1. For each (role, location) pair in your search list, call web_search:
   - Query: "{role}" "{location}" jobs site:linkedin.com/jobs
2. Extract up to {jobs_per_search} LinkedIn job URLs from results.
3. For each URL, call fetch_url to read the job description.
4. Decide if the job matches the candidate profile. Skip if clearly mismatched.
5. For matching jobs, call apply_to_job with the URL, title, and company.
6. After processing all jobs, output a JSON array named RESULTS:
   RESULTS: [{"title": "...", "company": "...", "url": "...", "status": "applied|skipped|failed"}]

## Matching criteria
- Match if: role level aligns, core skills overlap ≥ 60%, not a contract/staffing agency post
- Skip if: requires clearance, relocation only, or experience gap > 3 years

Always output the RESULTS array at the end, even if empty.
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


async def _playwright_apply(url: str, title: str, company: str, profile: dict) -> dict:
    """Attempt LinkedIn Easy Apply for a job posting."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=profile.get("headless", False))
        context = await browser.new_context()
        page = await context.new_page()
        try:
            # Log in to LinkedIn
            await page.goto("https://www.linkedin.com/login", timeout=30000)
            await page.fill("#username", profile["linkedin_email"])
            await page.fill("#password", profile["linkedin_password"])
            await page.click('[type="submit"]')
            await page.wait_for_timeout(3000)

            # Navigate to job
            await page.goto(url, timeout=30000)
            await page.wait_for_timeout(2000)

            # Look for Easy Apply button
            easy_apply = page.locator("button:has-text('Easy Apply')").first
            if not await easy_apply.is_visible(timeout=5000):
                return {"status": "no_easy_apply", "message": "No Easy Apply button found"}

            await easy_apply.click()
            await page.wait_for_timeout(2000)

            # Fill in common form fields
            name_field = page.locator("input[id*='name'], input[placeholder*='name' i]").first
            if await name_field.is_visible(timeout=2000):
                await name_field.fill(profile["name"])

            email_field = page.locator("input[type='email']").first
            if await email_field.is_visible(timeout=2000):
                await email_field.fill(profile["linkedin_email"])

            phone_field = page.locator("input[id*='phone'], input[placeholder*='phone' i]").first
            if await phone_field.is_visible(timeout=2000):
                await phone_field.fill(profile.get("phone", ""))

            # Upload resume if path provided
            resume_path = profile.get("resume_path", "")
            if resume_path:
                upload = page.locator("input[type='file']").first
                if await upload.is_visible(timeout=2000):
                    await upload.set_input_files(resume_path)

            # Click Submit / Next buttons (multi-step forms)
            for _ in range(5):
                submit = page.locator(
                    "button:has-text('Submit application'), "
                    "button:has-text('Submit'), "
                    "button:has-text('Next')"
                ).first
                if await submit.is_visible(timeout=3000):
                    label = await submit.inner_text()
                    await submit.click()
                    await page.wait_for_timeout(2000)
                    if "Submit" in label:
                        break
                else:
                    break

            return {"status": "applied", "message": f"Applied to {title} at {company}"}

        except Exception as e:
            return {"status": "failed", "message": str(e)}
        finally:
            await browser.close()


# Shared browser session (reused across apply calls within one run)
_apply_results: list[dict] = []


async def find_and_apply(profile: dict) -> list[dict]:
    """
    Main entry point for Agent 1.

    profile keys: name, background, roles, locations, jobs_per_search,
                  linkedin_email, linkedin_password, resume_path, headless
    Returns list of {title, company, url, status}.
    """
    roles = profile.get("roles", [])
    locations = profile.get("locations", [])
    jobs_per_search = profile.get("jobs_per_search", 5)

    search_list = "\n".join(
        f"- {role} in {loc}" for role in roles for loc in locations
    )

    initial_message = (
        f"Find and apply to jobs for this candidate.\n\n"
        f"Candidate: {profile['name']}\n"
        f"Background: {profile['background']}\n\n"
        f"Search for ({jobs_per_search} jobs per query):\n{search_list}"
    )

    system = SYSTEM_PROMPT.replace("{jobs_per_search}", str(jobs_per_search))

    # apply_to_job needs async; wrap in a sync tool_handler with asyncio
    def tool_handler(tool_name: str, tool_input: dict) -> str:
        if tool_name == "fetch_url":
            return _fetch_url(tool_input["url"])
        if tool_name == "apply_to_job":
            result = asyncio.get_event_loop().run_until_complete(
                _playwright_apply(
                    tool_input["url"],
                    tool_input.get("title", ""),
                    tool_input.get("company", ""),
                    profile,
                )
            )
            _apply_results.append({
                "title":   tool_input.get("title", ""),
                "company": tool_input.get("company", ""),
                "url":     tool_input["url"],
                "status":  result["status"],
            })
            return json.dumps(result)
        return json.dumps({"error": f"Unknown tool: {tool_name}"})

    def on_text(text: str):
        print(f"[job_finder] {text[:200]}")

    final_text = run_claude_loop(system, TOOLS, tool_handler, initial_message, on_text)

    # Parse RESULTS array from final response
    match = re.search(r"RESULTS:\s*(\[.*?\])", final_text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # Fall back to what we collected via tool calls
    return _apply_results
