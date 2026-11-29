"""
Job Fetcher Module - Fetches jobs from Indeed API and alternative sources
Supports Indeed Publisher API, RSS feeds, and email alert parsing
"""
import os
import json
import requests
import feedparser
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
import re
from pathlib import Path


@dataclass
class Job:
    """Standardized job data structure"""
    id: str
    title: str
    company: str
    location: str
    description: str
    url: str
    source: str
    posted_date: str
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    job_type: Optional[str] = None  # full-time, contract, remote, hybrid
    remote: bool = False


class IndeedAPIFetcher:
    """Fetch jobs from Indeed Publisher API"""

    BASE_URL = "https://api.indeed.net/ads/apisearch"

    def __init__(self, publisher_id: str, user_agent: str = "JobHunter/1.0"):
        self.publisher_id = publisher_id
        self.user_agent = user_agent

    def fetch_jobs(self, query: str, location: str, radius: int = 50,
                   limit: int = 50, start: int = 0) -> List[Job]:
        """Fetch jobs from Indeed API"""
        params = {
            "publisher": self.publisher_id,
            "q": query,
            "l": location,
            "radius": radius,
            "limit": limit,
            "start": start,
            "format": "json",
            "v": "2",
            "useragent": self.user_agent,
            "userip": "1.2.3.4",  # Required but can be dummy for server-side
            "sort": "date",
            "jt": "fulltime",  # fulltime, parttime, contract, internship, temporary
        }

        try:
            response = requests.get(self.BASE_URL, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()

            jobs = []
            for result in data.get("results", []):
                job = Job(
                    id=result.get("jobkey", ""),
                    title=result.get("jobtitle", ""),
                    company=result.get("company", ""),
                    location=result.get("formattedLocationFull", ""),
                    description=result.get("snippet", ""),
                    url=result.get("url", ""),
                    source="indeed_api",
                    posted_date=result.get("date", ""),
                    salary_min=self._parse_salary(result.get("salary", ""))[0],
                    salary_max=self._parse_salary(result.get("salary", ""))[1],
                    job_type=result.get("jobtype", ""),
                    remote="remote" in result.get("formattedLocationFull", "").lower()
                )
                jobs.append(job)

            return jobs
        except Exception as e:
            print(f"Indeed API error: {e}")
            return []

    def _parse_salary(self, salary_str: str) -> tuple:
        """Parse salary string to min/max"""
        if not salary_str:
            return (None, None)
        # Simple parsing - can be enhanced
        numbers = re.findall(r'[\d,]+', salary_str.replace(',', ''))
        if len(numbers) >= 2:
            return (int(numbers[0]), int(numbers[1]))
        elif len(numbers) == 1:
            val = int(numbers[0])
            return (val, val)
        return (None, None)


class RSSFeedFetcher:
    """Fetch jobs from RSS feeds (Indeed, LinkedIn, company career pages)"""

    def __init__(self):
        self.feeds = {
            "indeed": "https://rss.indeed.com/rss?q={query}&l={location}",
            "linkedin": "https://www.linkedin.com/jobs/search?keywords={query}&location={location}&rss=1",
        }

    def fetch_jobs(self, query: str, location: str, source: str = "indeed") -> List[Job]:
        """Fetch jobs from RSS feed"""
        url_template = self.feeds.get(source, self.feeds["indeed"])
        url = url_template.format(query=requests.utils.quote(query),
                                   location=requests.utils.quote(location))

        try:
            feed = feedparser.parse(url)
            jobs = []

            for entry in feed.entries[:50]:
                job = Job(
                    id=entry.get("id", entry.get("link", "")),
                    title=entry.get("title", ""),
                    company=self._extract_company(entry),
                    location=entry.get("location", location),
                    description=entry.get("summary", entry.get("description", "")),
                    url=entry.get("link", ""),
                    source=f"rss_{source}",
                    posted_date=entry.get("published", ""),
                    remote="remote" in entry.get("title", "").lower() or
                           "remote" in entry.get("summary", "").lower()
                )
                jobs.append(job)

            return jobs
        except Exception as e:
            print(f"RSS fetch error ({source}): {e}")
            return []

    def _extract_company(self, entry) -> str:
        """Extract company from RSS entry"""
        # Try various fields
        for field in ["author", "company", "publisher"]:
            if field in entry:
                return entry[field]
        # Parse from title: "Job Title at Company"
        title = entry.get("title", "")
        if " at " in title:
            return title.split(" at ")[-1].split(" in ")[0].strip()
        return "Unknown"


class EmailAlertParser:
    """Parse job alert emails (for LinkedIn/Indeed daily digests)"""

    def __init__(self, email_account: str = None, password: str = None,
                 imap_server: str = "imap.gmail.com"):
        self.email_account = email_account
        self.password = password
        self.imap_server = imap_server

    def fetch_recent_alerts(self, days_back: int = 1) -> List[Job]:
        """Fetch and parse job alert emails"""
        # Placeholder - requires email credentials
        # Implementation would use imaplib to fetch and parse emails
        return []


class JobFetcher:
    """Main job fetcher orchestrating multiple sources"""

    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self.indeed_fetcher = None
        self.rss_fetcher = RSSFeedFetcher()

        if self.config.get("indeed_publisher_id"):
            self.indeed_fetcher = IndeedAPIFetcher(
                self.config["indeed_publisher_id"]
            )

    def _load_config(self, config_path: str) -> Dict:
        """Load configuration from JSON file"""
        default_config = {
            "indeed_publisher_id": os.environ.get("INDEED_PUBLISHER_ID", ""),
            "target_roles": [
                "Quality Engineer", "Automation Engineer", "Power BI Analyst",
                "QA Automation Engineer", "Test Automation Engineer", "SDET",
                "Software Quality Engineer", "QA Lead"
            ],
            "target_cities": ["Bangalore", "Hyderabad", "Pune", "Mumbai"],
            "keywords": [
                "Selenium", "Python", "SQL", "Power BI", "Azure DevOps",
                "Jira", "API Testing", "Automation", "QA", "Test"
            ],
            "exclude_keywords": ["senior lead", "principal", "architect", "manager"],
            "max_jobs_per_source": 50,
            "days_back": 1
        }

        if Path(config_path).exists():
            with open(config_path) as f:
                user_config = json.load(f)
                default_config.update(user_config)

        return default_config

    def fetch_all_jobs(self) -> List[Job]:
        """Fetch jobs from all configured sources"""
        all_jobs = []

        # Build search queries from target roles and keywords
        queries = self._build_queries()

        for query in queries:
            for city in self.config["target_cities"]:
                # Try Indeed API first
                if self.indeed_fetcher:
                    jobs = self.indeed_fetcher.fetch_jobs(
                        query=query,
                        location=city,
                        limit=self.config["max_jobs_per_source"]
                    )
                    all_jobs.extend(jobs)

                # Fallback to RSS
                jobs = self.rss_fetcher.fetch_jobs(
                    query=query,
                    location=city,
                    source="indeed"
                )
                all_jobs.extend(jobs)

        # Deduplicate by job ID or URL
        seen = set()
        unique_jobs = []
        for job in all_jobs:
            key = job.id or job.url
            if key not in seen:
                seen.add(key)
                unique_jobs.append(job)

        return unique_jobs

    def _build_queries(self) -> List[str]:
        """Build search queries from roles and keywords"""
        queries = []

        # Role-based queries
        for role in self.config["target_roles"]:
            queries.append(role)

        # Keyword combinations
        keywords = self.config["keywords"]
        for i in range(0, len(keywords), 3):
            combo = " ".join(keywords[i:i+3])
            queries.append(combo)

        return queries[:10]  # Limit to avoid rate limits


def main():
    """Test the job fetcher"""
    fetcher = JobFetcher()
    jobs = fetcher.fetch_all_jobs()
    print(f"Fetched {len(jobs)} unique jobs")

    for job in jobs[:5]:
        print(f"- {job.title} at {job.company} ({job.location}) [{job.source}]")


if __name__ == "__main__":
    main()