#!/usr/bin/env python3
"""
JobHunter AI - Main Orchestrator
Fetches jobs, matches against profile, generates daily digest
"""
import os
import json
import sys
import argparse
from datetime import datetime
from pathlib import Path
from typing import List, Dict

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from job_fetcher import JobFetcher, Job
from job_matcher import JobMatcher
from daily_digest import DigestGenerator, EmailNotifier, SlackNotifier, NotionTracker


class JobHunter:
    """Main orchestrator for job hunting automation"""

    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self.fetcher = JobFetcher(config_path)
        self.matcher = JobMatcher(
            profile_path="user_profile.json",
            api_key=self.config.get("anthropic_api_key")
        )
        self.digest_generator = DigestGenerator("user_profile.json")
        self.email_notifier = EmailNotifier(
            username=self.config.get("email_username"),
            password=self.config.get("email_password")
        )
        self.slack_notifier = SlackNotifier(
            webhook_url=self.config.get("slack_webhook_url")
        )
        self.notion_tracker = NotionTracker(
            token=self.config.get("notion_token"),
            database_id=self.config.get("notion_database_id")
        )

    def _load_config(self, config_path: str) -> Dict:
        """Load configuration"""
        with open(config_path) as f:
            return json.load(f)

    def _convert_to_job_objects(self, raw_jobs: List[Job]) -> List[Job]:
        """Ensure all jobs are Job objects"""
        converted = []
        for job in raw_jobs:
            if isinstance(job, Job):
                converted.append(job)
            elif isinstance(job, dict):
                converted.append(Job(**job))
        return converted

    def run(self, top_n: int = None, save_only: bool = False) -> List[Job]:
        """Run the complete job hunting pipeline"""
        print("=" * 60)
        print("🎯 JobHunter AI - Starting Daily Run")
        print(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)

        # Step 1: Fetch jobs
        print("\n📥 Step 1: Fetching jobs from all sources...")
        raw_jobs = self.fetcher.fetch_all_jobs()
        print(f"   Found {len(raw_jobs)} unique jobs")

        if not raw_jobs:
            print("   ⚠️ No jobs found. Check API keys and configuration.")
            return []

        # Step 2: Convert to Job objects
        jobs = self._convert_to_job_objects(raw_jobs)

        # Step 3: Filter by exclude keywords
        print("\n🔍 Step 2: Filtering excluded keywords...")
        filtered_jobs = self._filter_excluded(jobs)
        print(f"   {len(filtered_jobs)} jobs after filtering")

        # Step 4: Match and score
        print("\n🧠 Step 3: AI matching and scoring...")
        top_n = top_n or self.config.get("top_n_results", 5)
        min_score = self.config.get("min_match_score", 5.0)

        matched_jobs = self.matcher.match_and_rank_jobs(filtered_jobs, top_n=top_n * 2)

        # Filter by minimum score
        final_jobs = [j for j in matched_jobs if j.match_score >= min_score][:top_n]

        print(f"\n📊 Results: {len(final_jobs)} jobs ≥ {min_score}/10")
        for i, job in enumerate(final_jobs, 1):
            print(f"   {i}. {job.title} at {job.company} - {job.match_score}/10")

        # Step 5: Generate digest
        print("\n📄 Step 4: Generating digest...")
        paths = self.digest_generator.save_digest(final_jobs)
        print(f"   Markdown: {paths['markdown']}")
        print(f"   HTML: {paths['html']}")
        print(f"   JSON: {paths['json']}")

        # Step 6: Send notifications (if not save_only)
        if not save_only:
            self._send_notifications(final_jobs)

        # Step 7: Track in Notion
        if self.config.get("notification_channels", {}).get("notion"):
            print("\n📝 Step 5: Tracking in Notion...")
            self.notion_tracker.create_application_entries(final_jobs)

        print("\n" + "=" * 60)
        print("✅ JobHunter AI - Run Complete")
        print("=" * 60)

        return final_jobs

    def _filter_excluded(self, jobs: List[Job]) -> List[Job]:
        """Filter out jobs with excluded keywords"""
        exclude = [k.lower() for k in self.config.get("exclude_keywords", [])]
        if not exclude:
            return jobs

        filtered = []
        for job in jobs:
            text = f"{job.title} {job.description}".lower()
            if not any(ex in text for ex in exclude):
                filtered.append(job)
            else:
                print(f"   Excluded: {job.title} at {job.company}")

        return filtered

    def _send_notifications(self, jobs: List[Job]):
        """Send notifications via configured channels"""
        channels = self.config.get("notification_channels", {})

        # Email
        if channels.get("email") and self.config.get("email_username"):
            print("\n📧 Sending email digest...")
            html = self.digest_generator.generate_html_digest(jobs)
            self.email_notifier.send_digest(
                to_email=self.config.get("email_username"),
                jobs=jobs,
                profile={"name": "Utkarsh Nema"},
                html_content=html
            )

        # Slack
        if channels.get("slack") and self.config.get("slack_webhook_url"):
            print("\n💬 Sending Slack digest...")
            self.slack_notifier.send_digest(
                jobs=jobs,
                profile={"name": "Utkarsh Nema"}
            )

    def test_components(self):
        """Test individual components"""
        print("Testing Job Fetcher...")
        jobs = self.fetcher.fetch_all_jobs()
        print(f"  Fetched {len(jobs)} jobs")

        print("\nTesting Job Matcher...")
        if jobs:
            matched = self.matcher.match_and_rank_jobs(jobs[:3], top_n=3)
            for job in matched:
                print(f"  {job.title}: {job.match_score}/10")

        print("\nTesting Digest Generator...")
        if jobs:
            paths = self.digest_generator.save_digest(jobs[:2])
            print(f"  Saved to {paths}")


def main():
    parser = argparse.ArgumentParser(description="JobHunter AI - Automated Job Hunting")
    parser.add_argument("--run", action="store_true", help="Run full pipeline")
    parser.add_argument("--test", action="store_true", help="Test components")
    parser.add_argument("--top-n", type=int, default=5, help="Number of top results")
    parser.add_argument("--save-only", action="store_true", help="Don't send notifications")
    parser.add_argument("--config", default="config.json", help="Config file path")

    args = parser.parse_args()

    hunter = JobHunter(args.config)

    if args.test:
        hunter.test_components()
    elif args.run:
        hunter.run(top_n=args.top_n, save_only=args.save_only)
    else:
        # Default: run with save_only for safety
        print("Running in safe mode (save_only=True). Use --run to send notifications.")
        hunter.run(top_n=args.top_n, save_only=True)


if __name__ == "__main__":
    main()