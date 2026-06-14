"""
Weekly Scheduler for the Agent Dev Trend Research Agent
========================================================
Run this script to launch the agent immediately (useful for testing),
or keep it running as a daemon to trigger every Friday at a configured time.

Usage:
    # Run once immediately (testing):
    python scheduler/run_weekly.py --now

    # Run as a daemon (fires every Friday at 08:00 local time):
    python scheduler/run_weekly.py

    # Run as a daemon at a custom time (24h format):
    python scheduler/run_weekly.py --time 09:30
"""
from dotenv import load_dotenv
load_dotenv()  # add this before all other imports that use env vars

import argparse
import asyncio
import logging
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

# Ensure the project root is on the path
sys.path.insert(0, str(Path(__file__).parent.parent))

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types as genai_types

from trend_researcher.agent import root_agent

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("agent_trend_researcher.log"),
    ],
)
logger = logging.getLogger("scheduler")


async def run_pipeline() -> str:
    """Executes the full research → analysis → email pipeline once."""
    logger.info("▶ Starting trend research pipeline …")

    session_service = InMemorySessionService()
    session = await session_service.create_session(
        app_name="agent_trend_researcher",
        user_id="scheduler",
    )

    runner = Runner(
        agent=root_agent,
        app_name="agent_trend_researcher",
        session_service=session_service,
    )

    trigger_message = genai_types.Content(
        role="user",
        parts=[
            genai_types.Part(
                text=(
                    "It's time to run this week's agent development trend research. "
                    "Please execute the full pipeline: research → analysis → email digest. "
                    f"Today is {datetime.now().strftime('%A, %B %d, %Y')}."
                )
            )
        ],
    )

    final_response = ""
    async for event in runner.run_async(
        user_id="scheduler",
        session_id=session.id,
        new_message=trigger_message,
    ):
        if event.is_final_response():
            # event.content can be None if the agent ended without a text reply
            if event.content and event.content.parts:
                final_response = event.content.parts[0].text
            logger.info("✅ Pipeline complete.")
            logger.info("Agent summary:\n%s", final_response or "(no text response)")

    return final_response


def seconds_until_next_friday(target_hour: int = 8, target_minute: int = 0) -> float:
    """Returns the number of seconds until the next Friday at target_hour:target_minute."""
    now = datetime.now()
    days_until_friday = (4 - now.weekday()) % 7  # Monday=0, Friday=4
    if days_until_friday == 0:
        # Today IS Friday — check if we've already passed the target time
        target_today = now.replace(hour=target_hour, minute=target_minute, second=0, microsecond=0)
        if now >= target_today:
            days_until_friday = 7  # next Friday

    next_friday = (now + timedelta(days=days_until_friday)).replace(
        hour=target_hour, minute=target_minute, second=0, microsecond=0
    )
    delta = (next_friday - now).total_seconds()
    logger.info(
        "⏰ Next run scheduled for %s (in %.1f hours)",
        next_friday.strftime("%A %B %d at %H:%M"),
        delta / 3600,
    )
    return delta


def parse_time(time_str: str) -> tuple[int, int]:
    """Parse 'HH:MM' into (hour, minute)."""
    try:
        h, m = time_str.split(":")
        return int(h), int(m)
    except ValueError:
        raise argparse.ArgumentTypeError(f"Invalid time format '{time_str}'. Use HH:MM.")


def check_env() -> bool:
    """Validate required environment variables are set."""
    required = {
        "GOOGLE_API_KEY": "Gemini API key (from Google AI Studio)",
        "GMAIL_SMTP_USER": "Your Gmail address (e.g. you@gmail.com)",
        "GMAIL_APP_PASSWORD": "Gmail App Password (not your login password — see README)",
        "DIGEST_RECIPIENT_EMAIL": "Email address to receive the weekly digest",
    }
    missing = []
    for key, desc in required.items():
        if not os.environ.get(key):
            missing.append(f"  {key} — {desc}")

    if missing:
        logger.error("❌ Missing required environment variables:\n%s", "\n".join(missing))
        logger.error("Set them in your .env file and re-run. See README.md for details.")
        return False
    return True


async def main():
    parser = argparse.ArgumentParser(description="Agent Dev Trend Research Scheduler")
    parser.add_argument(
        "--now",
        action="store_true",
        help="Run the pipeline immediately (skips Friday scheduling).",
    )
    parser.add_argument(
        "--time",
        default="08:00",
        help="Time to send the Friday digest in HH:MM format (default: 08:00).",
    )
    args = parser.parse_args()

    if not check_env():
        sys.exit(1)

    hour, minute = parse_time(args.time)

    if args.now:
        logger.info("🚀 Running pipeline immediately (--now flag set).")
        result = await run_pipeline()
        print("\n" + "=" * 60)
        print("PIPELINE RESULT:")
        print("=" * 60)
        print(result)
        return

    logger.info("🤖 Agent Dev Trend Researcher daemon started.")
    logger.info("📬 Digest recipient: %s", os.environ.get("DIGEST_RECIPIENT_EMAIL"))
    logger.info("📅 Schedule: Every Friday at %02d:%02d", hour, minute)

    while True:
        wait_seconds = seconds_until_next_friday(hour, minute)
        logger.info("💤 Sleeping for %.1f hours …", wait_seconds / 3600)
        await asyncio.sleep(wait_seconds)

        try:
            await run_pipeline()
        except Exception as exc:
            logger.exception("💥 Pipeline failed with error: %s", exc)
            logger.info("Will retry next Friday.")


if __name__ == "__main__":
    asyncio.run(main())
