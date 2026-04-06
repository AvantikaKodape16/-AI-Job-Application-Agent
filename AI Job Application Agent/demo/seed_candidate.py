"""Seed demo candidate"""
from src.database import DatabaseManager, init_db
from src.config import settings
from datetime import date

def seed_demo_candidate():
    """Create demo candidate with realistic profile"""
    
    # Create candidate
    candidate = DatabaseManager.create_candidate(
        name="Alex Johnson",
        email="alex.johnson@email.com",
        phone="+1-555-123-4567",
        location="San Francisco, CA",
        linkedin_url="https://linkedin.com/in/alexjohnson",
        github_url="https://github.com/alexjohnson",
        resume_path=str(settings.demo_resume_path)
    )
    
    # Add work history
    DatabaseManager.add_work_history(
        candidate.id,
        company="TechCorp Inc",
        title="Senior Software Engineer",
        start_date="2021-06-01",
        description="Led backend architecture for distributed systems. Managed team of 4 engineers."
    )
    
    DatabaseManager.add_work_history(
        candidate.id,
        company="StartupXYZ",
        title="Full Stack Engineer",
        start_date="2019-03-01",
        end_date="2021-05-31",
        description="Built and deployed scalable web applications using Python and React."
    )
    
    DatabaseManager.add_work_history(
        candidate.id,
        company="WebServices LLC",
        title="Junior Developer",
        start_date="2020-01-01",
        end_date="2019-02-28",
        description="Developed REST APIs and frontend components."
    )
    
    # Add education
    DatabaseManager.add_education(
        candidate.id,
        institution="University of California, Berkeley",
        degree="BS",
        field="Computer Science",
        graduation_date="2019-05-15"
    )
    
    # Add skills
    skills = [
        ("Python", "expert"),
        ("JavaScript", "advanced"),
        ("React", "advanced"),
        ("PostgreSQL", "advanced"),
        ("AWS", "intermediate"),
        ("Docker", "intermediate"),
        ("Kubernetes", "intermediate"),
        ("System Design", "advanced"),
        ("Agile/Scrum", "advanced"),
    ]
    
    for skill, proficiency in skills:
        DatabaseManager.add_skill(candidate.id, skill, proficiency)
    
    # Add custom answers
    custom_answers = {
        "sponsorship_required": "No, I'm a US citizen",
        "notice_period": "2 weeks",
        "salary_expectation": "$150,000 - $180,000",
        "willing_to_relocate": "Open to relocation with visa sponsorship",
        "how_heard_about_job": "LinkedIn",
        "availability": "Immediately",
        "work_authorization": "US Citizen",
        "visa_sponsorship": "Not required",
        "remote_preference": "Hybrid - minimum 3 days in office",
        "willing_to_travel": "Up to 10%",
    }
    
    for key, value in custom_answers.items():
        DatabaseManager.add_custom_answer(candidate.id, key, value)
    
    print(f"✅ Demo candidate created: {candidate.id}")
    print(f"   Name: {candidate.name}")
    print(f"   Email: {candidate.email}")
    print(f"   Location: {candidate.location}")
    
    return candidate.id

if __name__ == "__main__":
    init_db()
    seed_demo_candidate()