# 🤖 Agent Dev Trend Researcher

An autonomous research agent built with **Google ADK** that monitors the AI agent development ecosystem and delivers a curated weekly digest to your email inbox every Friday.

---

## What It Does

Every week, the agent:

1. **Researches** — Runs targeted Google searches across 10 topic clusters: new frameworks, memory advances, multi-agent patterns, tool use improvements, research papers, production case studies, open-source projects, and lab announcements.
2. **Analyses** — Deduplicates, clusters, and ranks findings into 4–6 thematic trend groups with insight paragraphs and a "Trend of the Week" highlight.
3. **Reports** — Composes a polished HTML email digest and delivers it to your inbox.

---

## Architecture

```
root_agent (orchestrator)
├── researcher_agent   — Google Search across 10 topic clusters
├── analyst_agent      — Deduplication, clustering, ranking, insight writing
└── reporter_agent     — HTML email composition + Gmail SMTP delivery
```

All agents are powered by `gemini-2.5-flash` via the Google ADK framework.

---

## Prerequisites

- **Python 3.11+**
- A **Google AI Studio API key** → [aistudio.google.com](https://aistudio.google.com/app/apikey)
- A **Gmail account** with a Gmail App Password (see below)

---

## Setup

### 1. Clone and create a virtual environment

```bash
git clone <your-repo-url>
cd agent_trend_researcher

python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in:

| Variable | Description |
|---|---|
| `GOOGLE_API_KEY` | Gemini API key from Google AI Studio |
| `GMAIL_SMTP_USER` | Your Gmail address (the sender) |
| `GMAIL_APP_PASSWORD` | Gmail App Password (16 chars, see below) |
| `DIGEST_RECIPIENT_EMAIL` | Where the digest gets delivered |

#### Creating a Gmail App Password

1. Enable **2-Step Verification** on your Google Account
2. Go to → [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
3. Create a new App Password, name it `ADK Trend Agent`
4. Copy the 16-character code (no spaces) into `.env`

> ⚠️ Never use your regular Gmail password. App Passwords are separate credentials that can be revoked independently.

### 4. Load environment variables

```bash
# Option A: source directly
export $(grep -v '^#' .env | xargs)

# Option B: use python-dotenv (already used by the scheduler automatically)
```

---

## Running

### Test run (execute immediately)

```bash
python3 scheduler/run_weekly.py --now
```

This runs the full pipeline right away — great for verifying your setup before leaving it to run autonomously.

### Daemon mode (fires every Friday at 08:00)

```bash
python3 scheduler/run_weekly.py
```

### Custom send time

```bash
python3 scheduler/run_weekly.py --time 09:30
```

### Interactive ADK web UI (for debugging)

```bash
adk web
```

Then open [http://localhost:8000](http://localhost:8000) and select `trend_researcher`.

---

## Deployment

### Option A: Linux VPS / Cloud VM (systemd)

1. Copy `deploy/agent-trend-researcher.service` to `/etc/systemd/system/`
2. Edit the `WorkingDirectory`, `User`, and `ExecStart` paths
3. Run:

```bash
sudo systemctl daemon-reload
sudo systemctl enable agent-trend-researcher
sudo systemctl start agent-trend-researcher
sudo journalctl -u agent-trend-researcher -f
```

### Option B: Docker

```bash
docker build -f deploy/Dockerfile -t agent-trend-researcher .

docker run -d \
  --name agent-trend-researcher \
  --env-file .env \
  --restart unless-stopped \
  agent-trend-researcher
```

### Option C: Cloud Run Jobs (Google Cloud)

```bash
gcloud run jobs create agent-trend-researcher \
  --image gcr.io/YOUR_PROJECT/agent-trend-researcher \
  --schedule "0 8 * * 5" \        # Every Friday at 08:00 UTC
  --region us-central1 \
  --set-env-vars GOOGLE_API_KEY=...,GMAIL_SMTP_USER=...,GMAIL_APP_PASSWORD=...,DIGEST_RECIPIENT_EMAIL=...
```

---

## Project Structure

```
agent_trend_researcher/
├── trend_researcher/
│   ├── __init__.py
│   └── agent.py          # All agents + custom tools defined here
├── scheduler/
│   └── run_weekly.py     # Scheduler daemon + CLI entry point
├── deploy/
│   ├── Dockerfile
│   └── agent-trend-researcher.service
├── .env.example          # Template — copy to .env and fill in
├── requirements.txt
└── README.md
```

---

## Customisation

| What to change | Where |
|---|---|
| Topics researched | `RESEARCHER_INSTRUCTION` in `agent.py` |
| Analysis depth / clusters | `ANALYST_INSTRUCTION` in `agent.py` |
| Email template / tone | `REPORTER_INSTRUCTION` in `agent.py` |
| Gemini model | `model=` parameter on each `LlmAgent` |
| Send day/time | `--time` flag and `seconds_until_next_friday()` in `run_weekly.py` |
| Number of search results | Adjust minimum/maximum counts in researcher instruction |

---

## Troubleshooting

**`GOOGLE_API_KEY` errors** — Ensure Google Search is enabled for your API key in AI Studio. The ADK `google_search` tool requires it.

**Gmail authentication errors** — Double-check your App Password. It must be 16 characters with no spaces. 2FA must be active on your account.

**Agent produces no results** — Try running `adk web` to inspect the agent's reasoning interactively.

**Email not arriving** — Check your spam folder. Gmail may flag automated senders initially.

---

## License

MIT
