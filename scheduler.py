#!/usr/bin/env python3
"""
Scheduler for JobHunter AI - Runs continuously and executes at scheduled time
"""
import schedule
import time
import sys
from pathlib import Path
from datetime import datetime
import threading

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from main import JobHunter
from config import load_config


def load_config(config_path: str = "config.json"):
    """Load configuration"""
    import json
    with open(config_path) as f:
        return json.load(f)


def run_job_hunt():
    """Run the job hunting pipeline"""
    print(f"\n⏰ [{datetime.now().strftime('%H:%M:%S')}] Starting scheduled run...")
    hunter = JobHunter()
    hunter.run()


def main():
    config = load_config()
    schedule_time = config.get("schedule_time", "08:00")
    timezone = config.get("timezone", "Asia/Kolkata")

    print("⏰ JobHunter AI Scheduler")
    print("=" * 40)
    print(f"Scheduled time: {schedule_time} ({timezone})")
    print(f"Current time: {datetime.now().strftime('%H:%M:%S')}")
    print("Press Ctrl+C to stop")
    print("=" * 40)

    # Schedule the job
    schedule.every().day.at(schedule_time).do(run_job_hunt)

    # Run once immediately for testing
    print("\n🧪 Running initial test...")
    run_job_hunt()

    # Keep running
    print(f"\n⏳ Scheduler running. Next run at {schedule_time}...")
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        print("\n👋 Scheduler stopped")


if __name__ == "__main__":
    main()