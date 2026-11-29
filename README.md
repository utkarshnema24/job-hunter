# JobHunter AI 🎯

Automated job hunting pipeline that finds, matches, and prepares applications for your target roles.

## Features

- **Multi-source job fetching**: Indeed API, RSS feeds, email alerts
- **AI-powered matching**: Claude 3.5 Sonnet scores jobs against your profile
- **Tailored content generation**: Custom resume bullets & cover letters per job
- **Daily digest**: Markdown, HTML, and JSON output
- **Multiple notification channels**: Email, Slack, Notion, file
- **Scheduled runs**: Daily at your preferred time
- **Free cloud deployment**: GitHub Actions workflow included

## Quick Start

### 1. Install Dependencies
```bash
cd Job_Hunting
python setup.py
# Edit .env with your API keys
python setup.py  # Run again after editing .env
```

### 2. Configure Your Profile
Your profile is already created at `user_profile.json` based on your resume.

### 3. Test Run
```bash
python main.py --test
```

### 4. Run Full Pipeline
```bash
python main.py --run
```

### 5. Schedule Daily Runs

**Option A: Windows Task Scheduler**
- Open Task Scheduler → Create Basic Task
- Trigger: Daily at 8:00 AM
- Action: `python.exe` with arguments `main.py --run`
- Start in: `C:\Users\utkar\Documents\Claude project\Job_Hunting`

**Option B: GitHub Actions (Free Cloud)**
- Push to GitHub repo
- Add secrets in repo settings:
  - `ANTHROPIC_API_KEY`
  - `INDEED_PUBLISHER_ID` (optional)
  - `EMAIL_USERNAME`, `EMAIL_PASSWORD`
  - `SLACK_WEBHOOK_URL`
  - `NOTION_TOKEN`, `NOTION_DATABASE_ID`
- Workflow runs daily at 8 AM IST automatically

**Option C: Python Scheduler (Continuous)**
```bash
python scheduler.py
```

## Configuration

### Required
- **ANTHROPIC_API_KEY**: Get from [console.anthropic.com](https://console.anthropic.com/)

### Optional
- **INDEED_PUBLISHER_ID**: Apply at [Indeed Publisher Program](https://ads.indeed.com/publisher)
- **Email**: Gmail app password for digest delivery
- **Slack**: Incoming webhook URL
- **Notion**: Integration token + database ID

## Project Structure

```
Job_Hunting/
├── main.py              # Main orchestrator
├── setup.py             # Setup & configuration
├── scheduler.py         # Continuous scheduler
├── config.json          # Configuration
├── user_profile.json    # Your profile (auto-generated)
├── requirements.txt     # Python dependencies
├── .env                 # Environment variables (create from template)
├── job_fetcher.py       # Job fetching (Indeed API, RSS)
├── job_matcher.py       # AI matching & scoring
├── daily_digest.py      # Digest generation & notifications
└── digests/             # Output folder (auto-created)
    ├── digest_2025-01-15.md
    ├── digest_2025-01-15.html
    └── jobs_20250115_080000.json
```

## Output Example

Each morning you get a digest like:

```markdown
# 🎯 Daily Job Digest - January 15, 2025

## 📊 Summary
- Total Jobs Analyzed: 47
- Top Matches (≥7/10): 3
- Good Matches (5-7/10): 5
- Average Score: 6.2/10

## 1. 🟢 QA Automation Engineer at TechCorp (9.2/10)
**Location:** Bangalore, Karnataka | **Source:** indeed

### Why This Matches:
- Exact match for QA Automation Engineer role
- Requires Selenium, Python, Azure DevOps - all core skills
- Located in Bangalore (target city)

### 📝 Tailored Resume Bullets:
- Designed and executed 150+ automated test scripts using Selenium and Python...
- Built and maintained regression test suites in Azure DevOps...

### ✉️ Cover Letter:
Dear Hiring Team...
```

## Customization

### Modify Target Roles/Cities
Edit `config.json`:
```json
{
  "target_roles": ["Your", "Roles"],
  "target_cities": ["Your", "Cities"]
}
```

### Adjust Scoring Threshold
```json
{
  "min_match_score": 6.0,
  "top_n_results": 5
}
```

### Add Keywords
```json
{
  "keywords": ["Your", "Keywords"],
  "exclude_keywords": ["senior lead", "manager"]
}
```

## Cost Estimation

- **Anthropic API**: ~$0.01-0.05 per job scored (Claude 3.5 Sonnet)
- **Daily run (50 jobs)**: ~$0.50-2.50
- **Monthly**: ~$15-75
- **GitHub Actions**: Free (2000 min/month)

## Legal & Ethics

- ✅ Uses official Indeed API (when configured)
- ✅ RSS feeds are public
- ✅ No auto-application (human reviews each)
- ✅ Respects rate limits
- ⚠️ Don't use scraping bots on LinkedIn/Indeed (ToS violation)

## Troubleshooting

| Issue | Solution |
|-------|----------|
| No jobs found | Check API keys, try RSS fallback |
| Low match scores | Adjust keywords in config.json |
| Email not sending | Use Gmail app password, not login password |
| Import errors | Run `pip install -r requirements.txt` |

## License

MIT - Feel free to customize for your job hunt!