#!/usr/bin/env python3
"""
Test script that works without external dependencies
Tests the core logic with mock data
"""
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict


@dataclass
class Job:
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
    job_type: Optional[str] = None
    remote: bool = False
    match_score: float = 0.0
    match_reasons: List[str] = None
    tailored_resume_bullets: List[str] = None
    cover_letter: str = None

    def __post_init__(self):
        if self.match_reasons is None:
            self.match_reasons = []
        if self.tailored_resume_bullets is None:
            self.tailored_resume_bullets = []


def load_profile():
    """Load user profile"""
    with open("user_profile.json") as f:
        return json.load(f)


def flatten_skills(profile):
    """Flatten all skills"""
    all_skills = []
    for category, skills in profile["core_skills"].items():
        all_skills.extend(skills)
    return all_skills


def fallback_scoring(job: Job, profile: Dict) -> tuple:
    """Keyword-based scoring without LLM"""
    score = 0.0
    reasons = []

    job_text = f"{job.title} {job.description}".lower()
    skills = [s.lower() for s in flatten_skills(profile)]

    # Role match
    role_keywords = ["qa", "quality", "test", "automation", "sdet", "power bi", "analyst", "automation engineer"]
    role_matches = sum(1 for kw in role_keywords if kw in job_text)
    score += min(role_matches * 1.5, 5)
    if role_matches > 0:
        reasons.append(f"Role keywords match: {role_matches} found")

    # Skills match
    skill_matches = sum(1 for s in skills if s in job_text)
    score += min(skill_matches * 0.3, 4)
    if skill_matches > 0:
        reasons.append(f"Skills match: {skill_matches} skills found")

    # Location match
    location_lower = job.location.lower()
    city_match = any(city.lower() in location_lower for city in profile["target_cities"])
    if city_match or job.remote:
        score += 2
        reasons.append("Location match (target city or remote)")

    # Experience
    if "year" in job_text:
        import re
        exp_match = re.search(r'(\d+)\+?\s*years?', job_text)
        if exp_match:
            req_years = int(exp_match.group(1))
            if req_years <= 7:
                score += 1
                reasons.append(f"Experience requirement ({req_years}+ years) matches")

    return (min(score, 10.0), reasons)


def generate_tailored_bullets(job: Job, profile: Dict) -> List[str]:
    """Generate tailored resume bullets (template-based)"""
    bullets = []

    # Check what skills are in the job description
    job_text = f"{job.title} {job.description}".lower()
    skills = flatten_skills(profile)

    matched_skills = [s for s in skills if s.lower() in job_text]

    # Template bullets based on matched skills
    if any(s in matched_skills for s in ["Selenium", "Python", "automation", "Automation"]):
        bullets.append("Designed and executed 150+ automated test scripts using Selenium and Python, reducing manual testing effort by 60% per release cycle")

    if any(s in matched_skills for s in ["Azure DevOps", "Jira", "Agile", "Scrum", "CI/CD", "Azure Pipelines"]):
        bullets.append("Built and maintained regression test suites in Azure DevOps, improving defect detection rate by 35% over 4 quarters")

    if any(s in matched_skills for s in ["Postman", "API", "Rest Assured", "API Testing"]):
        bullets.append("Performed comprehensive API testing with Postman and Rest Assured, validating RESTful services across microservices architecture")

    if any(s in matched_skills for s in ["SQL", "Database", "SAP HANA", "Synapse", "Microsoft Fabric", "Denodo"]):
        bullets.append("Conducted database validation and ETL testing using SQL across SAP HANA, Synapse, and Microsoft Fabric platforms")

    if any(s in matched_skills for s in ["Power BI", "Qlik Sense", "Report", "Dashboard", "Data Visualization"]):
        bullets.append("Developed Power BI dashboards for test metrics reporting, enabling data-driven quality decisions for stakeholders")

    if any(s in matched_skills for s in ["Cypress", "Playwright", "JMeter", "k6", "Performance"]):
        bullets.append("Currently exploring Cypress, Playwright, and performance testing with JMeter/k6 for modern test automation stack")

    # Ensure we have at least 4 bullets
    default_bullets = [
        "Collaborated with cross-functional teams in Agile/Scrum environment, using Jira for defect tracking and Azure Pipelines for CI/CD",
        "Led SIT and UAT cycles with 15+ stakeholders, producing findings reports that shaped deployment decisions",
        "Standardized 150+ test cases within Azure DevOps testing framework, increasing coverage of critical features by 40%",
        "Mentored junior team members on test automation best practices and AI-assisted testing tools (GitHub Copilot, Gemini)"
    ]

    for bullet in default_bullets:
        if len(bullets) >= 5:
            break
        if bullet not in bullets:
            bullets.append(bullet)

    return bullets[:5]


def generate_cover_letter(job: Job, profile: Dict) -> str:
    """Generate cover letter (template-based)"""
    matched_skills = [s for s in flatten_skills(profile) if s.lower() in f"{job.title} {job.description}".lower()]
    top_skills = matched_skills[:3] if matched_skills else ["Selenium", "Python", "Azure DevOps"]

    return f"""Dear Hiring Team,

I'm writing to express my interest in the {job.title} position at {job.company}. With 6.8 years of experience as a Software Quality Engineer specializing in test automation, I've built and maintained Selenium/Python frameworks that reduced manual testing by 60% and improved defect detection by 35%.

In my current role at Infosys, I execute 150+ automated test scripts per release, manage regression suites in Azure DevOps, and collaborate with cross-functional teams using Jira and Agile methodologies. My expertise spans API testing (Postman, Rest Assured), database validation (SQL, SAP HANA, Synapse), and test reporting with Power BI — all aligned with your requirements for {', '.join(top_skills)}.

I'm particularly drawn to this role because of its focus on quality engineering and automation. My recent certification in Generative AI for Software Testing (Rahul Shetty, 2025) has equipped me with AI-assisted test design capabilities using GitHub Copilot and Gemini, which I'm eager to apply to accelerate test creation and maintenance.

I'd welcome the opportunity to discuss how my automation expertise and quality-first mindset can contribute to {job.company}'s engineering excellence.

Best regards,
{profile['name']}
{profile['linkedin']}
{profile['email']} | {profile['phone']}"""


def generate_digest(jobs: List[Job], profile: Dict) -> str:
    """Generate markdown digest"""
    date_str = datetime.now().strftime("%B %d, %Y")

    md = f"""# 🎯 Daily Job Digest - {date_str}

**Prepared for:** {profile['name']} ({profile['email']})
**Target Roles:** {', '.join(profile['target_roles'])}
**Target Cities:** {', '.join(profile['target_cities'])}

---

## 📊 Summary
- **Total Jobs Analyzed:** {len(jobs)}
- **Top Matches (≥7/10):** {len([j for j in jobs if j.match_score >= 7])}
- **Good Matches (5-7/10):** {len([j for j in jobs if 5 <= j.match_score < 7])}
- **Average Score:** {sum(j.match_score for j in jobs) / len(jobs):.1f}/10

---

"""

    for i, job in enumerate(jobs, 1):
        score_emoji = "🟢" if job.match_score >= 7 else "🟡" if job.match_score >= 5 else "🔴"
        remote_tag = " 🏠 Remote" if job.remote else ""

        md += f"""## {i}. {score_emoji} {job.title} at {job.company}
**Score:** {job.match_score}/10 | **Location:** {job.location}{remote_tag} | **Source:** {job.source}
**Posted:** {job.posted_date} | **URL:** {job.url}

### Why This Matches:
"""

        for reason in job.match_reasons:
            md += f"- {reason}\n"

        if job.tailored_resume_bullets:
            md += f"\n### 📝 Tailored Resume Bullets:\n"
            for bullet in job.tailored_resume_bullets:
                md += f"- {bullet}\n"

        if job.cover_letter:
            md += f"\n### ✉️ Cover Letter:\n"
            md += f"```\n{job.cover_letter}\n```\n"

        md += f"\n---\n\n"

    md += f"""## 🎯 Next Steps
1. **Review** the top matches above
2. **Customize** resume bullets if needed
3. **Apply** using Simplify extension (one-click) or company portal
4. **Track** applications in Careerflow/Notion

## 🔧 Automation Status
- ✅ Job fetching: Indeed API + RSS (configure API keys)
- ✅ AI matching: Keyword-based (add ANTHROPIC_API_KEY for LLM scoring)
- ✅ Resume tailoring: Template-based per job
- ✅ Cover letters: Template-based per job
- 📅 Next run: Tomorrow 8:00 AM

---
*Generated by JobHunter AI • {datetime.now().strftime("%Y-%m-%d %H:%M")}*
"""

    return md


def main():
    """Run test pipeline with mock jobs"""
    print("🧪 JobHunter AI - Test Pipeline")
    print("=" * 50)

    # Load profile
    profile = load_profile()
    print(f"✅ Loaded profile: {profile['name']}")

    # Create mock jobs (simulating what fetcher would return)
    mock_jobs = [
        Job(
            id="1",
            title="QA Automation Engineer",
            company="TechCorp Solutions",
            location="Bangalore, Karnataka",
            description="We are looking for a QA Automation Engineer with Selenium, Python, Azure DevOps, API testing experience. 5+ years experience required. Work with Agile/Scrum team.",
            url="https://indeed.com/job/1",
            source="indeed",
            posted_date="2025-01-15",
            remote=False
        ),
        Job(
            id="2",
            title="Power BI Analyst",
            company="DataInsights Inc",
            location="Hyderabad, Telangana",
            description="Power BI Analyst needed for data visualization and reporting. SQL, Power BI, Qlik Sense, DAX experience required. 3-6 years experience.",
            url="https://indeed.com/job/2",
            source="indeed",
            posted_date="2025-01-15",
            remote=True
        ),
        Job(
            id="3",
            title="Test Automation Engineer - Selenium/Python",
            company="AutomationFirst Ltd",
            location="Pune, Maharashtra",
            description="Test Automation Engineer with Selenium, Python, Pytest, CI/CD pipelines. Azure DevOps, Jenkins, GitHub Actions experience preferred. 4-7 years.",
            url="https://indeed.com/job/3",
            source="indeed",
            posted_date="2025-01-15",
            remote=False
        ),
        Job(
            id="4",
            title="Software Quality Engineer",
            company="QualitySystems Pvt Ltd",
            location="Mumbai, Maharashtra",
            description="Software Quality Engineer for manual and automation testing. Selenium, Postman, Jira, SQL. Experience with API testing and database testing. 5-8 years.",
            url="https://indeed.com/job/4",
            source="indeed",
            posted_date="2025-01-15",
            remote=False
        ),
        Job(
            id="5",
            title="SDET - Python/Playwright",
            company="ModernTech Solutions",
            location="Bangalore, Karnataka",
            description="SDET role with Python, Playwright, Cypress, API automation. CI/CD with GitHub Actions. 4+ years experience. Remote friendly.",
            url="https://indeed.com/job/5",
            source="indeed",
            posted_date="2025-01-15",
            remote=True
        ),
        Job(
            id="6",
            title="Senior Java Developer",
            company="JavaCorp",
            location="Pune, Maharashtra",
            description="Senior Java Developer with Spring Boot, Microservices, 10+ years experience. Lead team of 5 developers.",
            url="https://indeed.com/job/6",
            source="indeed",
            posted_date="2025-01-15",
            remote=False
        ),
        Job(
            id="7",
            title="QA Lead - Automation",
            company="LeadTech Inc",
            location="Hyderabad, Telangana",
            description="QA Lead for automation team. Selenium, Python, team management, 8+ years experience. Manage 10+ QA engineers.",
            url="https://indeed.com/job/7",
            source="indeed",
            posted_date="2025-01-15",
            remote=False
        ),
    ]

    print(f"\n📥 Processing {len(mock_jobs)} mock jobs...")

    # Score each job
    scored_jobs = []
    for job in mock_jobs:
        score, reasons = fallback_scoring(job, profile)
        job.match_score = score
        job.match_reasons = reasons

        # Generate tailored content for jobs scoring >= 5
        if score >= 5.0:
            job.tailored_resume_bullets = generate_tailored_bullets(job, profile)
            job.cover_letter = generate_cover_letter(job, profile)

        scored_jobs.append(job)
        print(f"  {job.title} at {job.company}: {score}/10")

    # Sort and filter
    scored_jobs.sort(key=lambda j: j.match_score, reverse=True)
    top_jobs = [j for j in scored_jobs if j.match_score >= 5.0][:5]

    print(f"\n📊 Top {len(top_jobs)} matches (≥5/10):")
    for i, job in enumerate(top_jobs, 1):
        print(f"  {i}. {job.title} at {job.company} - {job.match_score}/10")

    # Generate digest
    print("\n📄 Generating digest...")
    digest = generate_digest(top_jobs, profile)

    # Save outputs
    output_dir = Path("digests")
    output_dir.mkdir(exist_ok=True)

    date_str = datetime.now().strftime("%Y-%m-%d")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    md_path = output_dir / f"digest_{date_str}.md"
    json_path = output_dir / f"jobs_{timestamp}.json"

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(digest)

    jobs_data = [asdict(job) for job in top_jobs]
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(jobs_data, f, indent=2, ensure_ascii=False)

    print(f"✅ Markdown digest: {md_path}")
    print(f"✅ JSON data: {json_path}")

    # Print preview
    print("\n" + "=" * 50)
    print("📋 DIGEST PREVIEW:")
    print("=" * 50)
    print(digest[:3000])
    print("\n... (truncated)")

    print("\n✅ Test pipeline complete!")
    print("\n📝 To enable full features:")
    print("   1. Add ANTHROPIC_API_KEY to .env for LLM scoring")
    print("   2. Add INDEED_PUBLISHER_ID for official API access")
    print("   3. Configure email/Slack/Notion in config.json")
    print("   4. Run: python main.py --run")


if __name__ == "__main__":
    main()