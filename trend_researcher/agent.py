"""
Agent Development Trend Research Agent
=======================================
A multi-agent system built with Google ADK that autonomously researches
emerging trends in AI agent development and delivers weekly email digests.

Architecture:
  root_agent (orchestrator)
    ├── researcher_agent   — searches for trends using Google Search
    ├── analyst_agent      — synthesises and categorises findings
    └── reporter_agent     — formats and sends the email digest via Gmail
"""

import os
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from google.adk.agents import LlmAgent
from google.adk.tools import google_search

# Gemini does not allow built-in tools (google_search) and custom function
# tools to be combined on the same agent. To avoid this, we inject the
# current date directly into agent instructions at startup rather than
# providing a get_current_date() tool.
_TODAY = datetime.now().strftime("%A, %B %d, %Y")


# ---------------------------------------------------------------------------
# Custom Tools
# ---------------------------------------------------------------------------

def send_email_digest(
    subject: str,
    html_body: str,
    recipient_email: str,
) -> dict:
    """
    Sends the weekly trend digest email via SMTP (Gmail).

    Args:
        subject: Email subject line.
        html_body: Full HTML content for the email body.
        recipient_email: The recipient's email address.

    Returns:
        A dict with 'status' ('success' or 'error') and a 'message'.
    """
    smtp_user = os.environ.get("GMAIL_SMTP_USER")
    smtp_password = os.environ.get("GMAIL_APP_PASSWORD")

    if not smtp_user or not smtp_password:
        return {
            "status": "error",
            "message": "GMAIL_SMTP_USER or GMAIL_APP_PASSWORD env var not set.",
        }

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = smtp_user
    msg["To"] = recipient_email
    msg.attach(MIMEText(html_body, "html"))

    try:
        recipients = [email.strip() for email in recipient_email.split(",") if email.strip()]
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(smtp_user, smtp_password)
            server.sendmail(smtp_user, recipients, msg.as_string())
        return {
            "status": "success",
            "message": f"Digest sent to {recipient_email} at {datetime.now().isoformat()}",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


# ---------------------------------------------------------------------------
# Sub-agents
# ---------------------------------------------------------------------------

RESEARCHER_INSTRUCTION = """
You are a specialist research agent focused on the AI agent development ecosystem.
Today's date is {today}.

Your job is to run a comprehensive set of Google searches to surface the latest
trends, frameworks, tools, papers, and community discussions from the PAST 7 DAYS.

Search for each of these topic clusters (run at least one search per cluster):

1. New AI agent frameworks and SDKs (e.g., LangGraph, CrewAI, AutoGen, Google ADK, Llama-agents)
2. Agent memory and context management advances
3. Multi-agent collaboration and orchestration patterns
4. Tool use and function-calling improvements
5. Agent evaluation and benchmarking
6. Production deployments and case studies
7. Research papers on autonomous agents
8. Agent safety, alignment, and reliability
9. Open-source agent projects gaining traction
10. Major announcements from AI labs related to agents (OpenAI, Anthropic, Google DeepMind, Meta)

For each search result, capture:
- Title of the article/paper/announcement
- Source URL
- Publication or announcement date (if available)
- A 1–2 sentence summary of why it's notable

Return a structured JSON object: 
{
  "retrieved_at": "<ISO datetime>",
  "results": [
    { "title": "...", "url": "...", "date": "...", "summary": "...", "category": "..." },
    ...
  ]
}
Include at minimum 15 items and up to 40. Prioritise recency and novelty.
"""

ANALYST_INSTRUCTION = """
You are a senior AI research analyst specialising in agent development trends.
Today's date is {today}. Use this for the "week_of" field in your output.

You will receive raw search results from the researcher agent. Your job is to:

1. DEDUPLICATE — remove near-identical items.
2. CATEGORISE — group items into 4–6 thematic trend clusters. Name each cluster
   with a punchy, descriptive title (e.g., "Memory Gets a Major Upgrade").
3. IDENTIFY SIGNALS — for each cluster, write a 2–3 sentence insight paragraph
   that explains WHY this trend matters and where it's heading.
4. RANK — order clusters from most to least significant based on community 
   impact, technical novelty, and production readiness signals.
5. HIGHLIGHT — pick 1 "Trend of the Week" — the single most important 
   development a practitioner should know about.
6. SURFACE READING LIST — curate the top 5–8 links worth reading in full.

Return a structured JSON object:
{
  "week_of": "<date string>",
  "trend_of_the_week": {
    "title": "...",
    "insight": "...",
    "url": "..."
  },
  "clusters": [
    {
      "title": "...",
      "insight": "...",
      "items": [
        { "title": "...", "url": "...", "why_it_matters": "..." },
        ...
      ]
    }
  ],
  "reading_list": [
    { "title": "...", "url": "...", "why_read": "..." }
  ]
}
"""

REPORTER_INSTRUCTION = """
You are a technical communications specialist. Today's date is {today}.
You receive a structured analysis JSON and must:

1. Compose a polished, professional HTML email digest.
2. Use clean, readable HTML with inline styles (no external CSS) so it 
   renders correctly in all email clients.
3. Structure:
   - Header with title "🤖 Agent Dev Weekly" and the week date
   - "Trend of the Week" highlighted box
   - One section per trend cluster, with bullet points per item
   - "Reading List" section with linked titles
   - Footer with unsubscribe note and "Generated by your ADK Research Agent"
4. Keep a technical-but-accessible tone — written for senior engineers and 
   AI practitioners who are busy and want signal, not noise.
5. After composing the HTML, call the send_email_digest tool with:
   - subject: "🤖 Agent Dev Weekly — <week date>"
   - html_body: the full HTML string
   - recipient_email: the value from the DIGEST_RECIPIENT_EMAIL environment variable

The recipient email will be provided to you in the context. Retrieve it using
Python's os.environ.get('DIGEST_RECIPIENT_EMAIL', '') convention — but since 
you are an agent, just know that the value has been injected into your context.
Use it exactly as provided.

Always confirm success by reporting the return value of send_email_digest.
"""

researcher_agent = LlmAgent(
    name="researcher_agent",
    model="gemini-2.5-flash",
    mode="single_turn",
    instruction=RESEARCHER_INSTRUCTION.replace("{today}", _TODAY),
    tools=[google_search],  # no custom tools — Gemini forbids mixing built-ins with functions
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
    description="Searches the web for the latest AI agent development trends and news.",
)

analyst_agent = LlmAgent(
    name="analyst_agent",
    model="gemini-2.5-flash",
    mode="single_turn",
    instruction=ANALYST_INSTRUCTION.replace("{today}", _TODAY),
    tools=[],  # pure reasoning — no tools needed
    description="Synthesises raw research into structured trend clusters and insights.",
)

reporter_agent = LlmAgent(
    name="reporter_agent",
    model="gemini-2.5-flash",
    mode="single_turn",
    instruction=REPORTER_INSTRUCTION.replace("{today}", _TODAY),
    tools=[send_email_digest],  # only custom tools here, no built-ins
    description="Formats the analysis into an HTML email digest and sends it.",
)


# ---------------------------------------------------------------------------
# Root Orchestrator Agent
# ---------------------------------------------------------------------------

ROOT_INSTRUCTION = """
You are the orchestrator of an autonomous weekly research pipeline about AI 
agent development trends. You coordinate three specialist sub-agents to 
produce and deliver a polished email digest every Friday.

Pipeline (follow this order strictly):

STEP 1 — Research
  Delegate to `researcher_agent`. Ask it to search for the latest agent 
  development trends from the past 7 days and return structured JSON results.

STEP 2 — Analysis
  Pass the full JSON from Step 1 to `analyst_agent`. Ask it to deduplicate, 
  cluster, rank, and synthesise the findings into a structured analysis JSON.
  Include today's date so it can label the "week of" correctly.

STEP 3 — Report & Send
  Pass the full analysis JSON from Step 2 to `reporter_agent`. Tell it to:
  - Compose the HTML email digest
  - Send it to: {recipient_email}
  - Return the delivery confirmation

After all three steps, summarise what happened:
  - How many trends were found
  - How many clusters were identified
  - Confirmation that the email was sent (or an error message if it failed)

If any step fails, describe the error clearly and do not proceed to the next step.
"""

recipient_email = os.environ.get("DIGEST_RECIPIENT_EMAIL", "you@example.com")

root_agent = LlmAgent(
    name="root_agent",
    model="gemini-2.5-flash",
    instruction=ROOT_INSTRUCTION.replace("{recipient_email}", recipient_email),
    sub_agents=[researcher_agent, analyst_agent, reporter_agent],
    description=(
        "Orchestrates the full weekly agent-dev trend research pipeline: "
        "research → analysis → email delivery."
    ),
)
