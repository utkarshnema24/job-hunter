"""
Job Matcher Module - Scores and ranks jobs against user profile using LLM
"""
import os
import json
import re
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
from datetime import datetime
import anthropic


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
    job_type: Optional[str] = None
    remote: bool = False
    # Added after matching
    match_score: float = 0.0
    match_reasons: List[str] = None
    tailored_resume_bullets: List[str] = None
    cover_letter: str = None

    def __post_init__(self):
        if self.match_reasons is None:
            self.match_reasons = []
        if self.tailored_resume_bullets is None:
            self.tailored_resume_bullets = []


@dataclass
class UserProfile:
    """User profile for matching"""
    name: str
    email: str
    phone: str
    linkedin: str
    location: str
    target_cities: List[str]
    target_roles: List[str]
    years_experience: float
    core_skills: Dict[str, List[str]]
    certifications: List[str]
    key_achievements: List[str]
    preferences: Dict


class JobMatcher:
    """Matches and scores jobs against user profile"""

    def __init__(self, profile_path: str = "user_profile.json",
                 api_key: str = None):
        self.profile = self._load_profile(profile_path)
        self.client = anthropic.Anthropic(
            api_key=api_key or os.environ.get("ANTHROPIC_API_KEY")
        )

    def _load_profile(self, profile_path: str) -> UserProfile:
        """Load user profile from JSON"""
        with open(profile_path) as f:
            data = json.load(f)
        return UserProfile(**data)

    def _flatten_skills(self) -> List[str]:
        """Flatten all skills into a single list"""
        all_skills = []
        for category, skills in self.profile.core_skills.items():
            all_skills.extend(skills)
        return all_skills

    def _build_skills_text(self) -> str:
        """Build formatted skills text for prompts"""
        sections = []
        for category, skills in self.profile.core_skills.items():
            sections.append(f"**{category.replace('_', ' ').title()}:** {', '.join(skills)}")
        return "\n".join(sections)

    def _build_achievements_text(self) -> str:
        """Build formatted achievements text"""
        return "\n".join([f"• {a}" for a in self.profile.key_achievements])

    def score_job(self, job: Job) -> Tuple[float, List[str]]:
        """
        Score a job against user profile using LLM
        Returns (score 0-10, list of reasons)
        """
        prompt = self._build_scoring_prompt(job)

        try:
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1000,
                temperature=0.3,
                messages=[{"role": "user", "content": prompt}]
            )

            result_text = response.content[0].text
            return self._parse_scoring_response(result_text)

        except Exception as e:
            print(f"LLM scoring error: {e}")
            # Fallback to keyword-based scoring
            return self._fallback_scoring(job)

    def _build_scoring_prompt(self, job: Job) -> str:
        """Build the scoring prompt for LLM"""
        skills_text = self._build_skills_text()
        achievements_text = self._build_achievements_text()

        return f"""You are an expert technical recruiter. Score this job posting against the candidate's profile.

CANDIDATE PROFILE:
- Name: {self.profile.name}
- Experience: {self.profile.years_experience} years
- Target Roles: {', '.join(self.profile.target_roles)}
- Target Cities: {', '.join(self.profile.target_cities)}
- Current Location: {self.profile.location}

SKILLS:
{skills_text}

KEY ACHIEVEMENTS:
{achievements_text}

CERTIFICATIONS:
{', '.join(self.profile.certifications)}

JOB POSTING:
- Title: {job.title}
- Company: {job.company}
- Location: {job.location}
- Description: {job.description}
- Remote: {job.remote}
- Job Type: {job.job_type}

SCORING CRITERIA (rate 0-10 for each, then give overall):
1. Role Match: How well does the title/responsibilities match target roles?
2. Skills Match: How many required skills does candidate have?
3. Location Match: Is it in target cities or remote?
4. Experience Match: Does required experience align with 6.8 years?
5. Growth Potential: Does it offer growth in areas candidate is learning?

OUTPUT FORMAT (JSON only):
{{
  "overall_score": 8.5,
  "role_match": 9,
  "skills_match": 8,
  "location_match": 10,
  "experience_match": 9,
  "growth_potential": 7,
  "reasons": [
    "Exact match for QA Automation Engineer role",
    "Requires Selenium, Python, Azure DevOps - all core skills",
    "Located in Bangalore (target city)",
    "6-8 years experience required - perfect match",
    "Opportunity to use Playwright/Cypress (learning goals)"
  ],
  "missing_skills": ["Cypress", "Playwright"],
  "red_flags": []
}}"""

    def _parse_scoring_response(self, response_text: str) -> Tuple[float, List[str]]:
        """Parse LLM scoring response"""
        try:
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                score = float(data.get("overall_score", 0))
                reasons = data.get("reasons", [])
                return (score, reasons)
        except Exception as e:
            print(f"Parse error: {e}")

        return (0.0, ["Failed to parse LLM response"])

    def _fallback_scoring(self, job: Job) -> Tuple[float, List[str]]:
        """Keyword-based fallback scoring"""
        score = 0.0
        reasons = []

        job_text = f"{job.title} {job.description}".lower()
        skills = [s.lower() for s in self._flatten_skills()]

        # Role match
        role_keywords = ["qa", "quality", "test", "automation", "sdet", "power bi", "analyst"]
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
        city_match = any(city.lower() in location_lower for city in self.profile.target_cities)
        if city_match or job.remote:
            score += 2
            reasons.append("Location match (target city or remote)")

        # Experience (rough heuristic)
        if "year" in job_text:
            exp_match = re.search(r'(\d+)\+?\s*years?', job_text)
            if exp_match:
                req_years = int(exp_match.group(1))
                if req_years <= 7:
                    score += 1
                    reasons.append(f"Experience requirement ({req_years}+ years) matches")

        return (min(score, 10.0), reasons)

    def generate_tailored_resume_bullets(self, job: Job) -> List[str]:
        """Generate tailored resume bullets for a specific job"""
        prompt = f"""Generate 4-5 tailored resume bullet points for this candidate applying to this job.

CANDIDATE:
- {self.profile.years_experience} years as Software Quality Engineer
- Core: Selenium, Python, SQL, Azure DevOps, Jira, Power BI, API Testing
- Achievements: 150+ test scripts, 60% manual testing reduction, 30% defect detection improvement, 95% test coverage

JOB:
- Title: {job.title}
- Company: {job.company}
- Description: {job.description[:2000]}

OUTPUT: 4-5 bullet points (each starting with strong action verb, quantified where possible, max 2 lines each). Focus on skills mentioned in job description. JSON array only."""

        try:
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=800,
                temperature=0.4,
                messages=[{"role": "user", "content": prompt}]
            )

            result_text = response.content[0].text
            json_match = re.search(r'\[.*\]', result_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())

        except Exception as e:
            print(f"Resume bullet generation error: {e}")

        # Fallback generic bullets
        return [
            f"Designed and executed 150+ automated test scripts using Selenium and Python, reducing manual testing effort by 60% per release cycle",
            f"Built and maintained regression test suites in Azure DevOps, improving defect detection rate by 35% over 4 quarters",
            f"Collaborated with cross-functional teams in Agile/Scrum environment, using Jira for defect tracking and Azure Pipelines for CI/CD",
            f"Performed API testing with Postman and database validation with SQL across SAP HANA, Synapse, and Microsoft Fabric platforms",
            f"Developed Power BI dashboards for test metrics reporting, enabling data-driven quality decisions for stakeholders"
        ]

    def generate_cover_letter(self, job: Job) -> str:
        """Generate tailored cover letter"""
        prompt = f"""Write a concise, professional cover letter for this application.

CANDIDATE: {self.profile.name}, {self.profile.years_experience} years QA/Automation experience
KEY SKILLS: Selenium, Python, SQL, Azure DevOps, Jira, Power BI, API Testing, AI-assisted testing
TARGET ROLE: {job.title} at {job.company}

JOB DESCRIPTION: {job.description[:1500]}

REQUIREMENTS:
- 3-4 paragraphs max
- Professional but personable tone
- Highlight 2-3 most relevant achievements
- Mention specific skills from job description
- No generic fluff
- Sign off with name and LinkedIn

OUTPUT: Plain text cover letter only."""

        try:
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=600,
                temperature=0.5,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text.strip()
        except Exception as e:
            print(f"Cover letter error: {e}")
            return self._fallback_cover_letter(job)

    def _fallback_cover_letter(self, job: Job) -> str:
        """Fallback cover letter"""
        return f"""Dear Hiring Team,

I'm writing to express my interest in the {job.title} position at {job.company}. With 6.8 years of experience as a Software Quality Engineer specializing in test automation, I've built and maintained Selenium/Python frameworks that reduced manual testing by 60% and improved defect detection by 35%.

In my current role at Infosys, I execute 150+ automated test scripts per release, manage regression suites in Azure DevOps, and collaborate with cross-functional teams using Jira and Agile methodologies. My expertise spans API testing (Postman, Rest Assured), database validation (SQL, SAP HANA, Synapse), and test reporting with Power BI — all aligned with your requirements.

I'm particularly drawn to this role because of its focus on [mention specific aspect from job description]. My recent certification in Generative AI for Software Testing (Rahul Shetty, 2025) has equipped me with AI-assisted test design capabilities using GitHub Copilot and Gemini, which I'm eager to apply.

I'd welcome the opportunity to discuss how my automation expertise and quality-first mindset can contribute to {job.company}'s engineering excellence.

Best regards,
{self.profile.name}
{self.profile.linkedin}
{self.profile.email} | {self.profile.phone}"""

    def match_and_rank_jobs(self, jobs: List[Job], top_n: int = 5) -> List[Job]:
        """Score all jobs and return top N"""
        print(f"Scoring {len(jobs)} jobs...")

        scored_jobs = []
        for i, job in enumerate(jobs):
            print(f"  [{i+1}/{len(jobs)}] {job.title} at {job.company}...")
            score, reasons = self.score_job(job)
            job.match_score = score
            job.match_reasons = reasons

            # Generate tailored content for top candidates
            if score >= 6.0:
                job.tailored_resume_bullets = self.generate_tailored_resume_bullets(job)
                job.cover_letter = self.generate_cover_letter(job)

            scored_jobs.append(job)

        # Sort by score descending
        scored_jobs.sort(key=lambda j: j.match_score, reverse=True)

        return scored_jobs[:top_n]


def main():
    """Test the matcher"""
    matcher = JobMatcher()

    # Create sample jobs for testing
    sample_jobs = [
        Job(
            id="1", title="QA Automation Engineer", company="TechCorp",
            location="Bangalore, Karnataka", description="We need Selenium, Python, Azure DevOps, API testing",
            url="https://example.com/1", source="indeed", posted_date="2025-01-15"
        ),
        Job(
            id="2", title="Power BI Analyst", company="DataInc",
            location="Hyderabad, Telangana", description="Power BI, SQL, Qlik Sense, data visualization",
            url="https://example.com/2", source="indeed", posted_date="2025-01-15"
        ),
        Job(
            id="3", title="Senior Java Developer", company="JavaCorp",
            location="Pune, Maharashtra", description="Spring Boot, Microservices, 10+ years exp",
            url="https://example.com/3", source="indeed", posted_date="2025-01-15"
        ),
    ]

    top_jobs = matcher.match_and_rank_jobs(sample_jobs, top_n=3)

    for job in top_jobs:
        print(f"\n{job.title} at {job.company} - Score: {job.match_score}/10")
        print(f"  Reasons: {job.match_reasons}")
        print(f"  Bullets: {len(job.tailored_resume_bullets)} generated")


if __name__ == "__main__":
    main()