# The Job Search Agent — Complete Setup Guide

I built a Claude agent that finds the hiring manager and recruiter for any job URL and drafts a personalized outreach email.

No code. No API keys. No subscriptions beyond Claude.

Setup takes 5 minutes.

---

## How it works

```
You paste a job URL
  -> Claude searches for the HM + recruiter
  -> Claude finds their email from public sources
  -> Claude drafts a personalized outreach email
  -> You copy it and send from Gmail
```

The ATS never sees it. The human behind the role does.

---

## What you need

- A Claude.ai account (Pro plan — needed for Projects + web search)
- That's it

No Tavily. No Proxycurl. No Hunter.io. No Python. No API keys.

---

## Setup — 5 minutes

### Step 1 — Create a new Project

1. Go to [claude.ai](https://claude.ai)
2. Click **Projects** in the left sidebar
3. Click **+ New Project**
4. Name it something like `Job Search Agent`

### Step 2 — Add the Project Instructions

1. Inside the project, click **Edit project instructions** (or "Set instructions")
2. Paste the entire contents of `PROJECT_INSTRUCTIONS.md` into the box
3. Click **Save**

This is the agent's brain — it tells Claude exactly how to find contacts and write outreach emails.

### Step 3 — Enable Web Search

1. In the project, look for **Tools** or **Capabilities** settings
2. Enable **Web Search**

This is what lets Claude search LinkedIn, Hunter.io, and company pages to find contacts. Without it, the agent can't look anything up.

---

## How to use it

Start a new conversation inside the Project. Then just paste:

```
Find the hiring manager and recruiter for this job and draft an outreach email.

Job URL: [paste URL here]

My name: Aman Goyal
About me: 2 years of software engineering experience, built ML pipelines at a Series A startup, looking for Senior SWE roles at Series B+ companies.
```

Claude will:
1. Search for the job posting details
2. Find the hiring manager on LinkedIn
3. Find the recruiter
4. Find their emails from public sources
5. Draft a short, personalized outreach email

---

## What you get back

Claude outputs everything in a clean format:

```
HIRING MANAGER
Name: Sarah Chen
Title: Engineering Manager, Platform
LinkedIn: linkedin.com/in/sarahchen
Email: sarah.chen@stripe.com (High confidence)

RECRUITER
Name: James Park
Title: Technical Recruiter
Email: j.park@stripe.com (Medium confidence)

OUTREACH EMAIL — HIRING MANAGER
Subject: Quick question about the platform team role

Hi Sarah,

I came across the Senior SWE role at Stripe — specifically the
distributed tracing work mentioned in the JD. I spent the last
2 years rebuilding observability at [Company], cutting p99 latency
by 60%.

Would you have 15 minutes this week or next?

Aman
```

Copy the email. Paste into Gmail. Send.

---

## Pro tips

**Paste your background once, reuse it.**
Add your name + background to the Project Instructions directly at the bottom. Then you never have to type it again — just paste the job URL.

**Ask for both contacts.**
After Claude returns the HM email, ask: *"Now find the recruiter too and draft a separate email for them."* Two emails = 2x the surface area.

**Tweak before sending.**
Tell Claude: *"Make it more casual"* or *"Reference the Series B announcement instead."* It'll rewrite in seconds.

**Verify the email.**
If confidence is Medium or Low, paste the email into [verify-email.org](https://verify-email.org) before sending. Free, instant.

**Follow up once.**
If no reply in 5 days, go back to the Project and ask: *"Write a one-line follow-up for the email I sent to Sarah Chen at Stripe."*

---

## Troubleshooting

**"I couldn't find the hiring manager"**
→ Ask Claude: *"Search for the engineering manager at [company] who manages [team]. Try multiple searches."* It'll dig deeper.

**Email confidence is Low**
→ Ask: *"What are the 3 most likely email formats for [company]? I'll verify them."*

**Job URL is behind a login**
→ Use the direct LinkedIn Jobs URL format: `linkedin.com/jobs/view/XXXXXXXXX` — these are publicly accessible without logging in.

**Claude says it can't access the URL**
→ Paste the job title + company name directly instead of the URL. Claude will search for the posting.

---

## The Project Instructions

The full instructions to paste into your Project are in `PROJECT_INSTRUCTIONS.md`.

They tell Claude:
- How to search for HMs and recruiters step by step
- How to find email addresses from public sources
- Exactly how to write the outreach email (tone, length, structure)
- What format to output the results in
- Good vs bad email examples

---

## Want more of this?

[Follow me on LinkedIn →](https://www.linkedin.com/in/amangoyal99/)
I make such posts every day to help you get hired 10x faster.
