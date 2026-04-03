# Multi-Agent Job Search System

An autonomous job search pipeline built on Claude. Four agents run in parallel to find jobs, apply via LinkedIn Easy Apply, send recruiter outreach, log everything to Google Sheets, and generate interview prep docs — so you only need to show up to interviews.

---

## Architecture

```
orchestrator.py
    │
    ├── Agent 1 · job_finder.py       Claude finds jobs + Playwright Easy Apply
    ├── Agent 2 · networking.py       Claude finds HM/recruiter + Gmail outreach
    ├── Agent 3 · tracker.py          Google Sheets logging
    └── Agent 4 · interview_prep.py   Research + saves prep_docs/{company}_{role}.txt

utils/
    ├── claude_loop.py    Shared agentic loop (web search + tool use)
    └── gmail.py          OAuth helpers for Gmail + Sheets
```

**Agent 1** web-searches LinkedIn, reads each JD, decides if it matches your profile, then drives a real browser to click Easy Apply and fill in your details.

**Agent 2** finds the hiring manager and recruiter for each applied job via web search, drafts a personalised cold email (<150 words), and sends it via Gmail — no confirmation prompt.

**Agent 3** writes every application and outreach email to a Google Sheet in real time, with columns for status, contact, reply, and interview scheduled.

**Agent 4** runs on-demand: researches a company + role and saves a structured prep doc covering culture, common questions, Glassdoor insights, and questions to ask.

Agents 2 and 3 run concurrently with `asyncio.gather` after Agent 1 finishes.

---

## Setup

### 1. Clone and install

```bash
git clone https://github.com/YOUR_USERNAME/job-search-agent.git
cd job-search-agent
pip install -r requirements.txt
playwright install chromium
```

### 2. API key

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

### 3. Gmail credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/) → APIs & Services → Credentials
2. Create an OAuth 2.0 Client ID (Desktop app)
3. Download as `gmail_credentials.json` and place it in the project root
4. Enable **Gmail API** and **Google Sheets API** + **Google Drive API** in your project

### 4. Edit config

Open `config.py` and fill in:

```python
YOUR_NAME        = "Alex Rivera"
YOUR_BACKGROUND  = "5 years backend..."
JOB_ROLES        = ["Senior Software Engineer"]
JOB_LOCATIONS    = ["San Francisco, CA", "Remote"]
JOBS_PER_SEARCH  = 5
LINKEDIN_EMAIL   = "you@email.com"
LINKEDIN_PASSWORD = "..."
RESUME_PATH      = "/path/to/resume.pdf"   # optional
```

---

## Run

```bash
# Full pipeline (find + apply + network + track)
python orchestrator.py

# Interview prep only
python orchestrator.py --prep "Stripe" "Senior SWE"

# Demo mode (real Claude reasoning, mocked apply + email)
python demo.py
```

**First run** opens two browser OAuth windows — one for Gmail (send scope) and one for Sheets (spreadsheet + drive). Tokens are cached to `token.pickle` / `sheets_token.pickle` for all future runs.

---

## Google Sheets output

A spreadsheet named **"Job Search Tracker"** is auto-created in your Google Drive with these columns:

| Company | Role | URL | Applied Date | Status | Contact Name | Contact Email | Outreach Sent | Reply | Interview Scheduled |
|---------|------|-----|-------------|--------|-------------|--------------|--------------|-------|-------------------|

---

## File structure

```
job-search-agent/
├── orchestrator.py          Entry point
├── config.py                Edit once — your profile + credentials
├── demo.py                  End-to-end sample (mocked side effects)
├── requirements.txt
├── agents/
│   ├── job_finder.py        Agent 1: web search + Playwright Easy Apply
│   ├── networking.py        Agent 2: HM/recruiter finder + Gmail outreach
│   ├── tracker.py           Agent 3: Google Sheets logging
│   └── interview_prep.py    Agent 4: research + prep doc generator
├── utils/
│   ├── claude_loop.py       Shared Claude agentic loop
│   └── gmail.py             OAuth + Gmail/Sheets helpers
├── prep_docs/               Interview prep docs saved here
└── agent.py                 Original single-agent script (unchanged)
```

---

## Notes

- `PLAYWRIGHT_HEADLESS = False` by default — the browser window stays visible so you can handle LinkedIn CAPTCHAs and MFA prompts
- LinkedIn Easy Apply works well; full-form applications on other sites may need manual fallback
- The networking agent sends emails automatically without asking for confirmation — review `agents/networking.py` if you want to add an approval step
- All agents use `claude-sonnet-4-6`

---

## Requirements

| Requirement | Notes |
|-------------|-------|
| `ANTHROPIC_API_KEY` | Get from [console.anthropic.com](https://console.anthropic.com) |
| `gmail_credentials.json` | Google Cloud OAuth Desktop app credentials |
| LinkedIn account | Email + password set in `config.py` |
| Python 3.10+ | For `list[dict]` type hints |
