"""Seed demo jobs"""
from src.database import DatabaseManager

# Real job URLs from different ATS platforms
DEMO_JOB_URLS = [
    # Workday
    "https://careers.workday.com/careers/home/requisition/000000XX",
    
    # Greenhouse
    "https://jobs.greenhouse.io/example/jobs/1234567",
    
    # Lever
    "https://jobs.lever.co/example/12345678-1234-1234-1234-123456789012",
    
    # LinkedIn
    "https://www.linkedin.com/jobs/view/1234567890/",
    
    # LinkedIn (alternative format)
    "https://www.linkedin.com/jobs/view/9876543210/",
    
    # Generic ATS
    "https://example-company.com/careers/senior-engineer",
]

def seed_demo_jobs(candidate_id: str):
    """Add demo jobs to queue"""
    job_companies = [
        ("TechCorp Careers", "Senior Software Engineer"),
        ("StartupGrowth", "Full Stack Engineer"),
        ("Innovation Labs", "Backend Engineer"),
        ("Digital Solutions", "Cloud Engineer"),
        ("Enterprise Tech", "Python Developer"),
        ("WebScale Systems", "DevOps Engineer"),
    ]
    
    added_jobs = []
    for (company, title), url in zip(job_companies, DEMO_JOB_URLS):
        job = DatabaseManager.add_job(
            candidate_id,
            url,
            company=company,
            title=title
        )
        added_jobs.append(url)
        print(f"✅ Added: {company} - {title}")
    
    return added_jobs

if __name__ == "__main__":
    from src.database import init_db
    init_db()
    seed_demo_jobs("demo_user")