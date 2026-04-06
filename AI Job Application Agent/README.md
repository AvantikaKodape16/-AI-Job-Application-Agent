# AI Job Application Agent 🤖

An end-to-end agentic pipeline that autonomously handles job applications. Takes a queue of job URLs, tailors resumes, generates cover letters, detects ATS platforms, fills forms intelligently, and submits automatically—all without human intervention.

## 🎯 Features

- **Autonomous Form Filling**: Detects form fields and fills them intelligently using candidate profile, custom answers, and LLM inference
- **Multi-ATS Support**: Detects and handles Workday, Greenhouse, Lever, LinkedIn, and custom forms
- **Candidate Database**: Structured schema storing personal info, work history, education, and custom Q&A
- **Human-in-the-Loop**: 30-second timeout for ambiguous fields; answers saved for future runs
- **Job Queue Management**: Processes jobs sequentially with backlog tracking
- **Resume Tailoring**: Generates role-specific resumes matching job descriptions
- **Cover Letter Generation**: Context-aware cover letters for each application
- **Error Logging**: Detailed tracking of failed applications and missing fields
- **Demo Ready**: Includes seeded candidate and real job URLs across 3+ ATS platforms

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- PostgreSQL (or SQLite for demo)
- Chrome/Chromium browser
- OpenAI API key (for LLM)

### Installation

```bash
# Clone repository
git clone https://github.com/yourusername/ai-job-application-agent.git
cd ai-job-application-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template and configure
cp .env.example .env
# Edit .env with your credentials:
# - OPENAI_API_KEY
# - DATABASE_URL (optional, defaults to SQLite)
# - BROWSER_TYPE (chromium or firefox)
```

### Run Demo

```bash
# Run the complete end-to-end pipeline
python main.py --mode demo

# Run with a specific candidate
python main.py --mode demo --candidate demo_user

# Process queue without demo
python main.py --mode queue

# View job status
python main.py --status
```

## 📊 Candidate Database Schema

### Core Tables

#### `candidates`
```sql
- id (UUID, PK)
- name (TEXT)
- email (TEXT, unique)
- phone (TEXT)
- location (TEXT)
- linkedin_url (TEXT)
- github_url (TEXT)
- resume_path (TEXT) -- path to PDF resume
- created_at (TIMESTAMP)
- updated_at (TIMESTAMP)
```

#### `work_history`
```sql
- id (UUID, PK)
- candidate_id (FK)
- company (TEXT)
- title (TEXT)
- start_date (DATE)
- end_date (DATE, nullable)
- description (TEXT)
```

#### `education`
```sql
- id (UUID, PK)
- candidate_id (FK)
- institution (TEXT)
- degree (TEXT)
- field (TEXT)
- graduation_date (DATE)
```

#### `skills`
```sql
- id (UUID, PK)
- candidate_id (FK)
- skill (TEXT)
- proficiency (TEXT) -- beginner, intermediate, advanced, expert
```

#### `custom_answers`
```sql
- id (UUID, PK)
- candidate_id (FK)
- question_key (TEXT) -- sponsorship_required, notice_period, salary_expectation, etc.
- answer (TEXT)
- created_at (TIMESTAMP)
- UNIQUE(candidate_id, question_key)
```

#### `jobs`
```sql
- id (UUID, PK)
- candidate_id (FK)
- url (TEXT, unique)
- company (TEXT)
- title (TEXT)
- ats_platform (TEXT) -- detected ATS type
- status (TEXT) -- queued, processing, completed, failed, backlog
- submitted_at (TIMESTAMP, nullable)
- failed_at (TIMESTAMP, nullable)
- failure_reason (TEXT, nullable)
- unanswered_fields (JSON) -- fields agent couldn't fill
- created_at (TIMESTAMP)
```

### Extending the Database

**Adding a new custom answer field:**

```python
from src.candidate_manager import add_custom_answer

# Automatically picked up on next run
add_custom_answer(
    candidate_id="user-123",
    question_key="remote_preference",
    answer="Hybrid - minimum 2 days in office"
)
```

**New answer types are automatically available** in form filling without code changes.

## 🔍 ATS Detection

The system detects ATS platforms through:

1. **URL Pattern Matching** - Identifies common domain patterns
2. **DOM Fingerprinting** - Analyzes page structure and class names
3. **Form Element Analysis** - Looks for ATS-specific field attributes

### Supported Platforms

- ✅ **Workday** - `workday.com`, `myworkday.com`
- ✅ **Greenhouse** - `greenhouse.io` domains
- ✅ **Lever** - `lever.co` domains
- ✅ **LinkedIn** - `linkedin.com/jobs/view`
- ✅ **Custom** - Generic HTML forms

**Detection is generalized** - not hardcoded per URL.

```python
from src.ats_detector import detect_ats

ats_type = detect_ats(page)
# Returns: "workday", "greenhouse", "lever", "linkedin", or "custom"
```

## 📋 Form Field Mapping

The system fills form fields using a **precedence chain**:

### Step 1: Profile Database
Looks for direct matches in candidate profile:
- Personal info (name, email, phone, address)
- Work history (job titles, companies, dates)
- Education (school, degree, graduation)
- Skills

### Step 2: Custom Answers
Checks key-value store for predefined answers:
- `sponsorship_required` → "No, I'm a US citizen"
- `notice_period` → "2 weeks"
- `salary_expectation` → "$150,000 - $170,000"
- `willing_to_relocate` → "Yes"
- `how_heard_about_job` → "LinkedIn"
- `demographic_questions` → Answers per field

### Step 3: LLM Inference
If field isn't in DB/custom answers, LLM infers reasonable answer based on:
- Candidate experience level
- Role requirements
- Job context
- Professional tone

### Step 4: Escalation
If ambiguous/sensitive and no answer found:
- **Triggers Human-in-the-Loop** (30 sec timeout)
- User responds → saved to custom answers
- No response → job moved to backlog
- Field logged as unanswered

### What Gets Logged

```json
{
  "job_id": "abc123",
  "status": "backlog",
  "unanswered_fields": [
    {
      "field_name": "salary_expectation",
      "field_type": "text",
      "reason": "No custom answer + user timeout"
    }
  ]
}
```

## 🔄 Human-in-the-Loop (HITL)

HITL triggers when the agent cannot confidently answer a form field.

### Flow

1. **Agent encounters ambiguous field** (e.g., "What's your current notice period?")
2. **30-second countdown starts** - user sees prompt in terminal
3. **User responds** → Answer saved to custom answers, continues processing
4. **Timeout (no response)** → Job moved to backlog, agent continues next job
5. **Submission is automatic** - once form complete, submits without approval

### Example

```
⏱️  HUMAN-IN-THE-LOOP: 30 seconds to respond
Field: "What is your notice period?"
Type: text_input
Job: Senior Engineer at TechCorp (Workday)

Your answer (or press Enter to skip):
```

If user enters "2 weeks", this gets saved:
```python
custom_answers["notice_period"] = "2 weeks"
# Automatically used in all future applications
```

If timeout → job goes to backlog for later retry.

## 📈 Scaling to Multiple Users & Concurrent Processing

### Single User (Current)
```
Job Queue → Agent → Browser → Submit → Next Job
```

### Multiple Users (Production)

**Architecture:**
```
┌─────────────────────────────────────────┐
│         Job Queue (Redis/RabbitMQ)      │
├─────────────────────────────────────────┤
│  [candidate_1: job_urls]                │
│  [candidate_2: job_urls]                │
│  [candidate_3: job_urls]                │
└─────────────────────────────────────────┘
         ↓         ↓         ↓
    ┌────────┐┌────────┐┌────────┐
    │Agent 1 ││Agent 2 ││Agent 3 │  (Workers)
    └────────┘└────────┘└────────┘
         ↓         ↓         ↓
┌─────────────────────────────────────────┐
│    Browserless Pool (concurrent)        │
│    - Isolate per user/candidate         │
│    - Reuse connections                  │
└─────────────────────────────────────────┘
         ↓         ↓         ↓
┌─────────────────────────────────────────┐
│      PostgreSQL (candidate DB)          │
│      - Shared candidate profiles        │
│      - Job tracking                     │
│      - Custom answers                   │
└─────────────────────────────────────────┘
```

**Implementation Steps:**

1. **Message Queue**: Redis for job distribution
   ```python
   # Queue jobs per candidate
   redis_client.lpush(f"queue:{candidate_id}", job_url)
   ```

2. **Worker Pool**: Deploy N agents
   ```bash
   # Scale horizontally
   gunicorn worker:app --workers 4
   ```

3. **Browserless**: Shared pool
   ```python
   # Connection pooling
   browserless = BrowserlessPool(max_connections=10)
   ```

4. **Database**: Postgres for concurrency
   ```python
   # ACID transactions per job
   async with db.transaction():
       # Update job status
   ```

5. **HITL Distributed**: Message broker for responses
   ```python
   # User response → Redis → Worker
   redis_client.publish(f"hitl:{job_id}", user_answer)
   ```

## 📝 Demo Data

The demo includes:
- **Seeded Candidate**: Mid-level software engineer with 3-4 years experience
- **Resume PDF**: Realistic resume in `demo/demo_resume.pdf`
- **6 Real Job URLs** across Workday, Greenhouse, Lever, LinkedIn
- **Pre-filled Custom Answers**: Common form questions

### Run Demo

```bash
python main.py --mode demo
```

**Demo shows:**
1. Database initialization
2. Candidate profile creation
3. Job queue setup
4. Real browser opening
5. ATS detection
6. Form filling (with HITL if needed)
7. Application submission
8. Job status tracking

## 🔐 Credentials & Security

All credentials via `.env` (never in code):

```bash
# .env
OPENAI_API_KEY=sk-...
DATABASE_URL=postgresql://user:pass@localhost/job_agent
BROWSERLESS_URL=http://localhost:3000
BROWSER_TYPE=chromium
LOG_LEVEL=INFO
HITL_TIMEOUT=30
```

## 📊 Monitoring & Logging

```python
# View application status
python main.py --status

# Output:
# Job ID           | Company        | Status    | ATS Platform
# ─────────────────────────────────────────────────────────────
# abc123           | TechCorp       | completed | Workday
# def456           | StartupXYZ     | backlog   | Greenhouse
# ghi789           | BigTech        | failed    | Lever
```

## 🧪 Testing

```bash
# Run all tests
pytest tests/

# Specific test file
pytest tests/test_ats_detector.py

# With coverage
pytest --cov=src tests/
```

## 🚨 Troubleshooting

### "Browser timeout" error
- Check internet connection
- Verify Browserless is running: `docker run -p 3000:3000 browserless/chrome`

### "Invalid OpenAI key"
- Verify `OPENAI_API_KEY` in `.env`
- Check key has API access (not just ChatGPT Plus)

### "Database connection failed"
- For demo (SQLite): Should auto-create
- For production (Postgres): Verify `DATABASE_URL` and server running

### Form fields not filling
- Check ATS detection in logs
- Verify field selectors match page structure
- Add field to custom answers manually

## 📖 Architecture & Design Decisions

### Why LangGraph?
- Multi-step workflows with state management
- Built-in error handling and retries
- Easy to debug execution flow

### Why Playwright?
- Cross-browser support
- Strong ATS compatibility
- Handles dynamic content well

### Why Custom DB Schema?
- Relational structure scales to many users
- Key-value custom answers avoid schema bloat
- Easy to audit candidate responses

### Why 30-Second HITL Timeout?
- Balances human input with automation
- User usually nearby (async check)
- Job backlog prevents complete failures

## 📄 License

MIT License - See LICENSE file

## 🤝 Contributing

Contributions welcome! Please:
1. Fork repository
2. Create feature branch
3. Add tests
4. Submit PR

## 📞 Support

Issues? Check:
1. `.env` configuration
2. Log files in `logs/`
3. GitHub Issues