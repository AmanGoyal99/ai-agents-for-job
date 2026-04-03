"""
Generates GUIDE.docx — Claude.ai Project setup guide.
Run: python3 create_doc.py
"""

from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


# ─── Helpers ──────────────────────────────────────────────────────────────────

def add_hyperlink(paragraph, text, url, bold=False, color=None):
    part = paragraph.part
    r_id = part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    run_elem = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rStyle = OxmlElement("w:rStyle")
    rStyle.set(qn("w:val"), "Hyperlink")
    rPr.append(rStyle)
    if bold:
        b = OxmlElement("w:b")
        rPr.append(b)
    if color:
        clr = OxmlElement("w:color")
        clr.set(qn("w:val"), color)
        rPr.append(clr)
    run_elem.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    run_elem.append(t)
    hyperlink.append(run_elem)
    paragraph._p.append(hyperlink)


def add_page_header(doc, text, url):
    """Add a branded header that appears on every page."""
    for section in doc.sections:
        header = section.header
        header.is_linked_to_previous = False
        # Clear default paragraph
        for p in header.paragraphs:
            p.clear()
        hp = header.paragraphs[0] if header.paragraphs else header.add_paragraph()
        hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        # Background shading on paragraph
        pPr = hp._p.get_or_add_pPr()
        pPr.append(shading("1A1A2E"))
        # Entire text is the hyperlink — URL hidden, display text only
        add_hyperlink(hp, text, url, bold=False, color="DDDDDD")


def shading(fill_hex):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    return shd


def heading(doc, text, level=1, rgb=(0x10, 0x10, 0x10)):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = RGBColor(*rgb)
    return h


def body(doc, text, italic=False, color=None, size=10):
    p = doc.add_paragraph(text)
    r = p.runs[0]
    r.font.size = Pt(size)
    r.font.italic = italic
    if color:
        r.font.color.rgb = RGBColor(*color)
    return p


def bullets(doc, items, size=10):
    for item in items:
        p = doc.add_paragraph(item, style="List Bullet")
        p.runs[0].font.size = Pt(size)


def code_block(doc, code: str):
    for line in code.strip().split("\n"):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.3)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(line if line else " ")
        run.font.name = "Courier New"
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(0x1E, 0x1E, 0x2E)
        pPr = p._p.get_or_add_pPr()
        pPr.append(shading("F4F4F5"))
    doc.add_paragraph()


def gap(doc):
    doc.add_paragraph()


# ─── Document ─────────────────────────────────────────────────────────────────

def build_doc():
    doc = Document()

    for section in doc.sections:
        section.top_margin    = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin   = Inches(1.15)
        section.right_margin  = Inches(1.15)

    # ── Page header (every page) ───────────────────────────────────
    add_page_header(
        doc,
        "I make such posts everyday to help you get hired 10x faster",
        "https://www.linkedin.com/in/amangoyal99/",
    )

    # ── Title ─────────────────────────────────────────────────────
    t = doc.add_heading("The Job Search Agent", level=0)
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in t.runs:
        run.font.color.rgb = RGBColor(0x10, 0x10, 0x10)

    sub = doc.add_paragraph("Complete Setup Guide — Claude.ai Project")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.runs[0].font.size = Pt(12)
    sub.runs[0].font.color.rgb = RGBColor(0x55, 0x55, 0x65)
    gap(doc)

    # ── Intro ─────────────────────────────────────────────────────
    body(doc,
        "I built a Claude agent that finds the hiring manager and recruiter for any job URL "
        "and drafts a personalized outreach email.\n\n"
        "No code. No API keys. No subscriptions beyond Claude.\n\n"
        "Setup takes 5 minutes.",
        size=11)
    gap(doc)

    # ── How it works ──────────────────────────────────────────────
    heading(doc, "How it works")
    code_block(doc, """\
You paste a job URL
  -> Claude searches for the HM + recruiter
  -> Claude finds their email from public sources
  -> Claude drafts a personalized outreach email
  -> You copy it and send from Gmail""")
    body(doc, "The ATS never sees it. The human behind the role does.")
    gap(doc)

    # ── What you need ─────────────────────────────────────────────
    heading(doc, "What you need")

    tbl = doc.add_table(rows=2, cols=2)
    tbl.style = "Table Grid"
    rows_data = [
        ("Requirement", "Details"),
        ("Claude Pro account", "Needed for Projects + web search (claude.ai/upgrade)"),
    ]
    for i, (a, b) in enumerate(rows_data):
        row = tbl.rows[i]
        for j, val in enumerate([a, b]):
            cell = row.cells[j]
            cell.text = val
            run = cell.paragraphs[0].runs[0]
            run.font.size = Pt(10)
            if i == 0:
                run.font.bold = True
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                cell._tc.get_or_add_tcPr().append(shading("1A1A2E"))

    gap(doc)
    body(doc, "No Tavily. No Proxycurl. No Hunter.io. No Python. No API keys.",
         italic=True, color=(0x22, 0x88, 0x44))
    gap(doc)

    # ── Setup ─────────────────────────────────────────────────────
    heading(doc, "Setup — 5 minutes")

    heading(doc, "Step 1 — Create a new Project", level=2, rgb=(0x22, 0x22, 0x33))
    bullets(doc, [
        "Go to claude.ai",
        "Click Projects in the left sidebar",
        "Click + New Project",
        'Name it "Job Search Agent"',
    ])
    gap(doc)

    heading(doc, "Step 2 — Add the Project Instructions", level=2, rgb=(0x22, 0x22, 0x33))
    bullets(doc, [
        'Inside the project, click "Edit project instructions"',
        "Paste the full contents of PROJECT_INSTRUCTIONS.md into the box",
        "Click Save",
    ])
    body(doc,
         "This is the agent's brain — it tells Claude exactly how to find contacts "
         "and write outreach emails.")
    gap(doc)

    heading(doc, "Step 3 — Enable Web Search", level=2, rgb=(0x22, 0x22, 0x33))
    bullets(doc, [
        'In the project settings, find "Tools" or "Capabilities"',
        "Enable Web Search",
    ])
    body(doc,
         "This lets Claude search LinkedIn, Hunter.io, and company pages. "
         "Without it the agent can't look anything up.")
    gap(doc)

    # ── How to use it ─────────────────────────────────────────────
    heading(doc, "How to use it")
    body(doc, "Start a new conversation inside the Project. Paste this:")
    code_block(doc, """\
Find the hiring manager and recruiter for this job and draft an outreach email.

Job URL: [paste URL here]

My name: Aman Goyal
About me: 2 years of software engineering experience, built ML pipelines
at a Series A startup, looking for Senior SWE roles at Series B+ companies.""")
    gap(doc)

    # ── What you get back ─────────────────────────────────────────
    heading(doc, "What you get back")
    code_block(doc, """\
HIRING MANAGER
Name: Sarah Chen
Title: Engineering Manager, Platform
LinkedIn: linkedin.com/in/sarahchen
Email: sarah.chen@stripe.com  (High confidence)

RECRUITER
Name: James Park
Title: Technical Recruiter
Email: j.park@stripe.com  (Medium confidence)

OUTREACH EMAIL
Subject: Quick question about the platform team role

Hi Sarah,

I came across the Senior SWE role at Stripe -- specifically the distributed
tracing work. I spent the last 2 years rebuilding observability at [Company],
cutting p99 latency by 60%.

Would you have 15 minutes this week or next?

Aman""")
    body(doc, "Copy the email. Paste into Gmail. Send.")
    gap(doc)

    # ── Pro tips ──────────────────────────────────────────────────
    heading(doc, "Pro tips")
    tips = [
        ("Paste your background once, reuse it",
         "Add your name + background to the Project Instructions directly. Then just paste the job URL each time."),
        ("Ask for both contacts",
         'After the HM email: "Now find the recruiter too and draft a separate email." Two emails = 2x the surface area.'),
        ("Tweak before sending",
         '"Make it more casual" or "Reference the Series B announcement instead." It rewrites in seconds.'),
        ("Verify the email",
         "If confidence is Medium or Low, check it at verify-email.org before sending. Free and instant."),
        ("Follow up once",
         'No reply in 5 days: "Write a one-line follow-up for the email I sent to Sarah Chen at Stripe."'),
    ]
    for title, detail in tips:
        p = doc.add_paragraph()
        r1 = p.add_run(title + " — ")
        r1.font.bold = True
        r1.font.size = Pt(10)
        r2 = p.add_run(detail)
        r2.font.size = Pt(10)
    gap(doc)

    # ── Troubleshooting ───────────────────────────────────────────
    heading(doc, "Troubleshooting")
    issues = [
        ('"I couldn\'t find the hiring manager"',
         'Say: "Search for the engineering manager at [company] who manages [team]. Try multiple searches."'),
        ("Email confidence is Low",
         'Ask: "What are the 3 most likely email formats for [company]? I\'ll verify them."'),
        ("Job URL is behind a login",
         "Use the direct LinkedIn Jobs URL: linkedin.com/jobs/view/XXXXXXXXX — publicly accessible."),
        ("Claude can't access the URL",
         "Paste the job title + company name directly. Claude will search for the posting."),
    ]
    for issue, fix in issues:
        p = doc.add_paragraph()
        r1 = p.add_run(issue + "\n")
        r1.font.bold = True
        r1.font.size = Pt(10)
        r2 = p.add_run("-> " + fix)
        r2.font.size = Pt(10)
        r2.font.color.rgb = RGBColor(0x44, 0x44, 0x55)
    gap(doc)

    # ── Project Instructions box ───────────────────────────────────
    heading(doc, "The Project Instructions (paste this into Claude)")
    body(doc,
         "Open PROJECT_INSTRUCTIONS.md and copy everything into your Project's instruction box. "
         "It tells Claude the exact search strategy, email rules, output format, and good/bad email examples.")
    gap(doc)

    # ── CTA ───────────────────────────────────────────────────────
    doc.add_paragraph("─" * 58).runs[0].font.color.rgb = RGBColor(0xCC, 0xCC, 0xCC)
    heading(doc, "Want more of this?")
    cta = doc.add_paragraph("I make such posts everyday to help you get hired 10x faster.  ")
    cta.runs[0].font.size = Pt(11)
    add_hyperlink(cta, "Follow me on LinkedIn ->", "https://www.linkedin.com/in/amangoyal99/", bold=True)

    doc.save("GUIDE.docx")
    print("GUIDE.docx created.")


if __name__ == "__main__":
    build_doc()
