#!/usr/bin/env python3
"""
Setup script for JobHunter AI
Run this first to configure the system
"""
import os
import json
import shutil
from pathlib import Path


def create_env_file():
    """Create .env file from template"""
    env_template = """# JobHunter AI Environment Variables
# Copy this to .env and fill in your values

# Anthropic API Key (required for AI matching)
# Get from: https://console.anthropic.com/
ANTHROPIC_API_KEY=

# Indeed Publisher API (optional - for official API access)
# Apply at: https://ads.indeed.com/publisher
INDEED_PUBLISHER_ID=

# Email (for digest delivery)
EMAIL_USERNAME=
EMAIL_PASSWORD=  # Use app password for Gmail

# Slack Webhook (for digest delivery)
# Create at: https://api.slack.com/messaging/webhooks
SLACK_WEBHOOK_URL=

# Notion (for application tracking)
# Get token at: https://www.notion.so/my-integrations
NOTION_TOKEN=
NOTION_DATABASE_ID=
"""

    env_path = Path(".env")
    if not env_path.exists():
        with open(env_path, "w") as f:
            f.write(env_template)
        print("✅ Created .env template - please fill in your values")
    else:
        print("ℹ️  .env already exists")


def create_config_from_env():
    """Update config.json with values from .env"""
    env_path = Path(".env")
    if not env_path.exists():
        print("⚠️  No .env file found - run setup first")
        return

    # Load .env
    env_vars = {}
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                env_vars[key.strip()] = value.strip()

    # Load config
    config_path = Path("config.json")
    with open(config_path) as f:
        config = json.load(f)

    # Update config with env values
    if env_vars.get("ANTHROPIC_API_KEY"):
        config["anthropic_api_key"] = env_vars["ANTHROPIC_API_KEY"]
    if env_vars.get("INDEED_PUBLISHER_ID"):
        config["indeed_publisher_id"] = env_vars["INDEED_PUBLISHER_ID"]
    if env_vars.get("EMAIL_USERNAME"):
        config["email_username"] = env_vars["EMAIL_USERNAME"]
    if env_vars.get("EMAIL_PASSWORD"):
        config["email_password"] = env_vars["EMAIL_PASSWORD"]
    if env_vars.get("SLACK_WEBHOOK_URL"):
        config["slack_webhook_url"] = env_vars["SLACK_WEBHOOK_URL"]
    if env_vars.get("NOTION_TOKEN"):
        config["notion_token"] = env_vars["NOTION_TOKEN"]
    if env_vars.get("NOTION_DATABASE_ID"):
        config["notion_database_id"] = env_vars["NOTION_DATABASE_ID"]

    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)

    print("✅ Updated config.json with .env values")


def install_dependencies():
    """Install Python dependencies"""
    import subprocess
    print("📦 Installing dependencies...")
    result = subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
                          capture_output=True, text=True)
    if result.returncode == 0:
        print("✅ Dependencies installed")
    else:
        print(f"❌ Install failed: {result.stderr}")


def setup_scheduler():
    """Show instructions for scheduling"""
    print("""
⏰ SCHEDULING OPTIONS:

1. Windows Task Scheduler (Recommended for Windows):
   - Open "Task Scheduler"
   - Create Basic Task → Daily at 8:00 AM
   - Action: Start a program
   - Program: python.exe (full path, e.g., C:\\Python311\\python.exe)
   - Arguments: main.py --run
   - Start in: C:\\Users\\utkar\\Documents\\Claude project\\Job_Hunting

2. cron (Linux/Mac/WSL):
   crontab -e
   0 8 * * * cd /path/to/Job_Hunting && python main.py --run

3. GitHub Actions (Free cloud scheduling):
   - Push to GitHub repo
   - Add secrets for API keys
   - Use .github/workflows/daily.yml (see below)

4. Python schedule library (run continuously):
   python scheduler.py
""")


def create_github_workflow():
    """Create GitHub Actions workflow for free cloud scheduling"""
    workflow_dir = Path(".github/workflows")
    workflow_dir.mkdir(parents=True, exist_ok=True)

    workflow = """name: Daily Job Hunt

on:
  schedule:
    - cron: '0 2 * * *'  # 8 AM IST = 2:30 AM UTC (adjust as needed)
  workflow_dispatch:  # Manual trigger

jobs:
  job-hunt:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Run JobHunter
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
          INDEED_PUBLISHER_ID: ${{ secrets.INDEED_PUBLISHER_ID }}
          EMAIL_USERNAME: ${{ secrets.EMAIL_USERNAME }}
          EMAIL_PASSWORD: ${{ secrets.EMAIL_PASSWORD }}
          SLACK_WEBHOOK_URL: ${{ secrets.SLACK_WEBHOOK_URL }}
          NOTION_TOKEN: ${{ secrets.NOTION_TOKEN }}
          NOTION_DATABASE_ID: ${{ secrets.NOTION_DATABASE_ID }}
        run: python main.py --run

      - name: Upload digest artifact
        uses: actions/upload-artifact@v4
        with:
          name: daily-digest
          path: digests/
          retention-days: 30
"""

    workflow_path = workflow_dir / "daily.yml"
    with open(workflow_path, "w") as f:
        f.write(workflow)
    print("✅ Created .github/workflows/daily.yml")


def verify_setup():
    """Verify all components are ready"""
    print("\n🔍 Verifying setup...")

    checks = {
        "config.json": Path("config.json").exists(),
        "user_profile.json": Path("user_profile.json").exists(),
        "main.py": Path("main.py").exists(),
        "job_fetcher.py": Path("job_fetcher.py").exists(),
        "job_matcher.py": Path("job_matcher.py").exists(),
        "daily_digest.py": Path("daily_digest.py").exists(),
        "requirements.txt": Path("requirements.txt").exists(),
        ".env": Path(".env").exists(),
    }

    all_pass = True
    for name, exists in checks.items():
        status = "✅" if exists else "❌"
        print(f"  {status} {name}")
        if not exists:
            all_pass = False

    # Check config values
    with open("config.json") as f:
        config = json.load(f)

    config_checks = {
        "anthropic_api_key": bool(config.get("anthropic_api_key")),
        "indeed_publisher_id": bool(config.get("indeed_publisher_id")),
    }

    for name, configured in config_checks.items():
        status = "✅" if configured else "⚠️ "
        print(f"  {status} {name} configured")

    if all_pass:
        print("\n✅ Setup complete! Run: python main.py --test")
    else:
        print("\n⚠️  Some files missing - run setup steps above")


if __name__ == "__main__":
    import sys

    print("🚀 JobHunter AI - Setup")
    print("=" * 40)

    create_env_file()
    print("\n📝 Please edit .env with your API keys, then run setup again")
    print("   Or continue to create GitHub Actions workflow...")

    # Check if .env has values
    env_path = Path(".env")
    if env_path.exists():
        with open(env_path) as f:
            content = f.read()
            if "ANTHROPIC_API_KEY=" in content and not content.split("ANTHROPIC_API_KEY=")[1].split("\n")[0].strip():
                print("\n⚠️  ANTHROPIC_API_KEY not set in .env")
            else:
                create_config_from_env()
                install_dependencies()
                create_github_workflow()
                verify_setup()
                setup_scheduler()